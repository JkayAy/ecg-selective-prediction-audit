import json
import tempfile
from pathlib import Path

from p5.labels import (DEFAULT_LABEL_MAP, MULTI, NONE, classify_chapman, classify_codes, classify_ptbxl,
                       load_label_map)

LM = load_label_map()
RHYTHM = {"SR", "SBRAD", "STACH", "SARRH", "AFIB", "AFLT", "PACE"}


def test_table_is_loaded_from_json_and_complete():
    assert DEFAULT_LABEL_MAP.name == "label_map_v0.1.json"
    assert LM.classes == ("SR", "SB", "ST", "SA", "AFIB")
    assert LM.ptbxl_statement_to_class == {"SR": "SR", "SBRAD": "SB", "STACH": "ST", "SARRH": "SA", "AFIB": "AFIB"}
    assert LM.chapman_snomed_to_class == {"426783006": "SR", "426177001": "SB", "427084000": "ST",
                                          "427393009": "SA", "164889003": "AFIB"}


def test_flutter_is_never_mapped_and_is_flagged():
    assert "164890007" not in LM.chapman_snomed_to_class
    assert "AFLT" not in LM.ptbxl_statement_to_class
    c, n = classify_chapman(["164890007"], LM)
    assert c.label_class == NONE and c.excluded_other is True and n == 1
    c, _ = classify_chapman(["164889003", "164890007"], LM)  # fibrillation + flutter
    assert c.label_class == "AFIB" and c.excluded_other is True
    c, _ = classify_ptbxl(["AFLT"], RHYTHM, LM)
    assert c.label_class == NONE and c.excluded_other is True


def test_single_multi_none_chapman():
    assert classify_chapman(["426177001"], LM)[0].label_class == "SB"
    assert classify_chapman(["426177001", "59118001"], LM)[0].label_class == "SB"  # + non-rhythm (RBBB)
    c, n = classify_chapman(["426783006", "164889003"], LM)
    assert c.label_class == MULTI and c.five_class_hits == ("SR", "AFIB") and n == 2
    assert classify_chapman(["59118001"], LM)[0].label_class == NONE
    assert classify_chapman([], LM)[0].label_class == NONE
    assert classify_chapman([" 426783006 ", "426783006"], LM)[0].label_class == "SR"  # repeats count once


def test_ptbxl_uses_rhythm_flag_only():
    c, n = classify_ptbxl(["NORM", "SR"], RHYTHM, LM)
    assert c.label_class == "SR" and n == 1
    c, n = classify_ptbxl(["SR", "SBRAD"], RHYTHM, LM)
    assert c.label_class == MULTI and n == 2
    # a mapped code that is not flagged as a rhythm statement is ignored
    c, n = classify_ptbxl(["SR"], {"AFIB"}, LM)
    assert c.label_class == NONE and n == 0


def test_two_codes_for_one_class_are_not_multi():
    table = {"a": "SR", "b": "SR"}
    c = classify_codes(["a", "b"], table, {}, LM.classes)
    assert c.label_class == "SR"


def test_bad_table_is_rejected():
    raw = json.loads(DEFAULT_LABEL_MAP.read_text())
    raw["chapman"]["excluded_other"]["164889003"] = "x"  # code both mapped and excluded
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "bad.json"
        p.write_text(json.dumps(raw))
        try:
            load_label_map(p)
        except ValueError:
            return
    raise AssertionError("inconsistent table was accepted")


def test_find_member_prefers_unique_shallowest():
    import tempfile, zipfile, pathlib
    from p5.zipio import find_member
    p = pathlib.Path(tempfile.mkdtemp()) / "z.zip"
    with zipfile.ZipFile(p, "w") as zf:
        zf.writestr("root/RECORDS", "a")
        zf.writestr("root/sub/01/RECORDS", "b")
        zf.writestr("root/sub/02/RECORDS", "c")
    with zipfile.ZipFile(p) as zf:
        assert find_member(zf, "RECORDS") == "root/RECORDS"
