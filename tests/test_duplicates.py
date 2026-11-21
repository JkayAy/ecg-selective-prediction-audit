import csv
import json
import tempfile
from pathlib import Path

import numpy as np

from helpers import hea_text, make_mat5, write_zip
from p5 import duplicates
from p5.duplicates import MatFormatError, hash_mat, parse_mat5, pick_signal

RNG = np.random.default_rng(0)
SIG_A = RNG.integers(-1000, 1000, size=(12, 50)).astype("<i2")
SIG_B = RNG.integers(-1000, 1000, size=(12, 50)).astype("<i2")


def test_parser_roundtrip_uncompressed_and_compressed():
    for compressed in (False, True):
        arrays = parse_mat5(make_mat5(SIG_A, compressed=compressed))
        sig = pick_signal(arrays)
        assert sig.name == "val" and sig.dims == (12, 50) and sig.mi_type == 3
        back = np.frombuffer(sig.data, dtype="<i2").reshape(sig.dims, order="F")
        assert (back == SIG_A).all()


def test_hash_ignores_header_text_and_matches_across_storage():
    a = make_mat5(SIG_A)
    b = bytearray(make_mat5(SIG_A))
    b[0:20] = b"DIFFERENT HEADER TXT"  # creation text differs, signal identical
    assert hash_mat(a)["sha256"] == hash_mat(bytes(b))["sha256"]
    assert hash_mat(a)["sha256"] == hash_mat(make_mat5(SIG_A, compressed=True))["sha256"]
    assert hash_mat(a)["sha256"] != hash_mat(make_mat5(SIG_B))["sha256"]
    assert hash_mat(a)["method"] == "int16_array"


def test_same_bytes_different_shape_do_not_match():
    flat = SIG_A.reshape(-1, order="F").reshape(50, 12)  # same bytes in memory order, other shape
    assert hash_mat(make_mat5(SIG_A))["key"] != hash_mat(make_mat5(flat))["key"]


def test_unparsable_file_uses_raw_region_fallback():
    junk = b"X" * 128 + b"payload-bytes"
    h = hash_mat(junk)
    assert h["method"] == "raw_region"
    assert hash_mat(junk)["sha256"] == h["sha256"]
    try:
        parse_mat5(b"\x89HDF" + b"\x00" * 200)
    except MatFormatError:
        pass
    else:
        raise AssertionError("HDF5 should be refused by the v5 parser")


def _zip(path: Path) -> Path:
    p = "WFDBRecords/01/"
    return write_zip(path, {
        # D1 and D2: identical signal, conflicting Dx (SR vs SB)
        p + "D1.hea": hea_text("D1", dx="426783006"), p + "D1.mat": make_mat5(SIG_A),
        p + "D2.hea": hea_text("D2", dx="426177001"), p + "D2.mat": make_mat5(SIG_A, compressed=True),
        # E1 and E2: identical signal, same labels (duplicate but not conflicting)
        p + "E1.hea": hea_text("E1", dx="164889003"), p + "E1.mat": make_mat5(SIG_B),
        p + "E2.hea": hea_text("E2", dx="164889003"), p + "E2.mat": make_mat5(SIG_B),
        # U: unique
        p + "U.hea": hea_text("U", dx="427084000"), p + "U.mat": make_mat5(RNG.integers(-9, 9, size=(12, 50))),
    })


def _run(tmp: Path, *extra):
    z = _zip(tmp / "c.zip")
    code = duplicates.main(["--chapman-zip", str(z), "--out-dir", str(tmp / "m"), "--runs-dir", str(tmp / "runs"),
                            "--logs-dir", str(tmp / "logs"), "--progress-every", "2", *extra])
    s = json.loads((tmp / "m" / "chapman_duplicates_summary.json").read_text())
    return code, s


def test_duplicates_with_conflicting_labels_are_detected():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        code, s = _run(tmp)
        assert code == 0
        assert s["n_mat_files_hashed"] == 5
        assert s["n_duplicate_groups"] == 2 and s["n_duplicate_pairs"] == 2
        assert s["n_records_in_duplicate_groups"] == 4
        assert s["n_groups_with_conflicting_dx_sets"] == 1
        assert s["n_pairs_with_conflicting_dx_sets"] == 1
        assert s["n_groups_with_conflicting_five_class_label"] == 1
        assert s["nothing_dropped"] is True
        rows = list(csv.DictReader(open(tmp / "m" / "chapman_duplicates.csv")))
        by = {r["record_id"]: r for r in rows}
        assert set(by) == {"D1", "D2", "E1", "E2"}
        assert by["D1"]["group_id"] == by["D2"]["group_id"] != by["E1"]["group_id"]
        assert by["D1"]["group_dx_conflict"] == "1" and by["D2"]["group_dx_conflict"] == "1"
        assert by["E1"]["group_dx_conflict"] == "0" and by["E2"]["group_class_conflict"] == "0"
        assert by["D1"]["signal_sha256"] == by["D2"]["signal_sha256"]
        assert by["D1"]["hash_method"] == "int16_array"
        assert {by["D1"]["label_class"], by["D2"]["label_class"]} == {"SR", "SB"}


def test_limit_option():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        code, s = _run(tmp, "--limit", "2")
        assert s["n_mat_files_hashed"] == 2 and s["limit_applied"] == 2
        # the first two .mat in archive order are D1 and D2: one conflicting duplicate pair
        assert s["n_duplicate_groups"] == 1 and s["n_groups_with_conflicting_dx_sets"] == 1


def test_sample_zip_inspection_mode():
    with tempfile.TemporaryDirectory() as d:
        z = _zip(Path(d) / "c.zip")
        info = duplicates.inspect_sample(z)
        assert info["arrays"][0]["name"] == "val" and info["arrays"][0]["dims"] == [12, 50]
        assert info["arrays"][0]["stored_type"] == "int16" and info["hash"]["method"] == "int16_array"


def test_mat4_int16_matrix_is_parsed_and_hashed():
    import struct
    import numpy as np
    from p5.duplicates import hash_mat, parse_mat4
    arr = np.arange(12 * 5, dtype="<i2").reshape(12, 5)
    blob = struct.pack("<5i", 30, 12, 5, 0, 4) + b"val\x00" + arr.T.tobytes()  # column-major
    a = parse_mat4(blob)[0]
    assert a.name == "val" and a.dims == (12, 5) and len(a.data) == 120
    h = hash_mat(blob)
    assert h["method"] == "int16_array" and h["dims"] == "12x5"
    # identical signal in another file hashes identically, a different one does not
    assert hash_mat(blob)["sha256"] == h["sha256"]
    other = struct.pack("<5i", 30, 12, 5, 0, 4) + b"val\x00" + (arr + 1).T.tobytes()
    assert hash_mat(other)["sha256"] != h["sha256"]
