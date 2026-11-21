"""Exact-duplicate ECG detection in Chapman-Shaoxing/Ningbo (no scipy).

Each record's signal is read from its ``.mat`` file inside the zip (streamed,
one member at a time, nothing extracted), hashed with SHA-256, and records with
identical hashes are grouped.  For every group the script reports whether the
Dx label sets of its members conflict.  It only DETECTS: nothing is dropped
here (the removal rule is a separate, logged decision).

MATLAB v5 reader (hand-written, standard library only)
------------------------------------------------------
* 128-byte header (116 text bytes, 8 subsystem bytes, 2 version bytes, 2
  endianness bytes 'IM' little / 'MI' big), then a sequence of data elements.
* Each element has an 8-byte tag (type, byte count) or a 4-byte "small element"
  tag; data are padded to 8 bytes.  miCOMPRESSED (15) elements are
  zlib-decompressed (``zlib`` is in the standard library) and parsed the same way.
* An miMATRIX (14) element holds: array flags (miUINT32), dimensions (miINT32),
  array name (miINT8) and the real part (numeric miXXX type).  Only numeric
  arrays are read; structs, cells, char and sparse arrays are skipped.
* The signal is the array named ``val`` if present, otherwise the largest
  numeric array.  Its stored bytes (little-endian int16 in the Chapman files, to
  be confirmed) are hashed with SHA-256.  Grouping key = (hash, dimensions,
  stored type), so the same bytes in a different shape never match.
* MATLAB v7.3 files are HDF5 and are not supported.  Fallback for any file
  this parser cannot read: SHA-256 of the raw bytes after the 128-byte header
  (``hash_method`` = ``raw_region``).  Identical signals written identically
  still match under the fallback; the same signal stored differently would not.

UNTESTED-ON-REAL-DATA: no real Chapman ``.mat`` file was available when this
was written.  The parser follows the MATLAB v5 file-format specification and is
tested on synthetic files built to that specification (and cross-checked once,
outside the test suite, against files written by scipy.io.savemat).  Before
trusting the counts, run once with ``--sample-zip PATH`` to print the parsed
structure of the first real ``.mat`` and confirm ``hash_method`` = ``int16_array``
(or whatever the real storage type is).

Usage::

    PYTHONPATH=src python3 -m p5.duplicates --chapman-zip PATH.zip [--limit N]
    PYTHONPATH=src python3 -m p5.duplicates --sample-zip PATH.zip      # format check only
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
import sys
import zipfile
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import runlog
from .audit_chapman import read_header
from .labels import DEFAULT_LABEL_MAP, classify_chapman, load_label_map
from .zipio import iter_members, stem

# MATLAB v5 data types
MI_INT8, MI_UINT8, MI_INT16, MI_UINT16, MI_INT32, MI_UINT32 = 1, 2, 3, 4, 5, 6
MI_SINGLE, MI_DOUBLE, MI_INT64, MI_UINT64, MI_MATRIX, MI_COMPRESSED = 7, 9, 12, 13, 14, 15
MI_NAMES = {1: "int8", 2: "uint8", 3: "int16", 4: "uint16", 5: "int32", 6: "uint32", 7: "single",
            9: "double", 12: "int64", 13: "uint64"}
MI_NUMERIC = set(MI_NAMES)
# MATLAB array classes that hold numeric data (mxDOUBLE_CLASS 6 .. mxUINT64_CLASS 15)
MX_NUMERIC_CLASSES = set(range(6, 16))
HEADER_BYTES = 128


class MatFormatError(Exception):
    """The file is not a MATLAB v5 file this parser can read."""


@dataclass(frozen=True)
class MatArray:
    """One numeric array read from a MAT-file."""

    name: str
    mx_class: int
    dims: tuple[int, ...]
    mi_type: int
    data: bytes  # stored bytes of the real part, in file byte order


def _read_tag(buf: bytes, pos: int, endian: str) -> tuple[int, int, int, int]:
    """Read an element tag at ``pos``.

    Returns (data_type, n_bytes, data_start, next_pos).  Handles the small
    element format (n_bytes <= 4 packed into an 8-byte whole).
    """
    if pos + 8 > len(buf):
        raise MatFormatError("truncated tag")
    word, second = struct.unpack_from(endian + "II", buf, pos)
    if word >> 16:  # small data element: byte count in the upper 16 bits
        dtype, nbytes = word & 0xFFFF, word >> 16
        if nbytes > 4:
            raise MatFormatError("bad small element")
        return dtype, nbytes, pos + 4, pos + 8
    dtype, nbytes = word, second
    start = pos + 8
    end = start + nbytes
    if end > len(buf):
        raise MatFormatError("element runs past end of data")
    nxt = end if dtype == MI_COMPRESSED else start + ((nbytes + 7) // 8) * 8
    return dtype, nbytes, start, nxt


def _parse_matrix(body: bytes, endian: str) -> MatArray | None:
    """Parse the sub-elements of one miMATRIX; None for non-numeric arrays."""
    pos = 0
    t, n, s, pos = _read_tag(body, pos, endian)
    if t != MI_UINT32 or n < 8:
        raise MatFormatError("array flags missing")
    flags_word = struct.unpack_from(endian + "I", body, s)[0]
    mx_class = flags_word & 0xFF
    is_complex = bool((flags_word >> 8) & 0x08)
    if mx_class not in MX_NUMERIC_CLASSES:
        return None
    t, n, s, pos = _read_tag(body, pos, endian)
    if t != MI_INT32:
        raise MatFormatError("dimensions missing")
    dims = struct.unpack_from(endian + f"{n // 4}i", body, s)
    t, n, s, pos = _read_tag(body, pos, endian)
    if t not in (MI_INT8, MI_UINT8):
        raise MatFormatError("array name missing")
    name = body[s:s + n].decode("ascii", errors="replace")
    t, n, s, pos = _read_tag(body, pos, endian)
    if t not in MI_NUMERIC:
        raise MatFormatError(f"unexpected real-part type {t}")
    if is_complex:
        # Real part only is hashed; complex ECG signals are not expected.
        pass
    return MatArray(name, mx_class, tuple(dims), t, bytes(body[s:s + n]))


def parse_mat5(data: bytes) -> list[MatArray]:
    """Return every numeric array in a MATLAB v5 file.

    Raises MatFormatError for HDF5 (v7.3), a bad header or malformed elements.
    """
    if data[:4] == b"\x89HDF":
        raise MatFormatError("MATLAB v7.3 (HDF5) is not supported")
    if len(data) < HEADER_BYTES:
        raise MatFormatError("shorter than the 128-byte header")
    endian_mark = data[126:128]
    if endian_mark == b"IM":
        endian = "<"
    elif endian_mark == b"MI":
        endian = ">"
    else:
        raise MatFormatError("bad endianness indicator")
    if struct.unpack_from(endian + "H", data, 124)[0] != 0x0100:
        raise MatFormatError("not a MAT-file version 5")
    arrays: list[MatArray] = []
    pos = HEADER_BYTES
    while pos + 8 <= len(data):
        t, n, s, nxt = _read_tag(data, pos, endian)
        body = data[s:s + n] if t in (MI_MATRIX, MI_COMPRESSED) else b""
        if t == MI_COMPRESSED:
            try:
                inner = zlib.decompress(body)
            except zlib.error as exc:
                raise MatFormatError(f"bad compressed element: {exc}") from exc
            it, inn, ist, _ = _read_tag(inner, 0, endian)
            if it != MI_MATRIX:
                pos = nxt
                continue
            body = inner[ist:ist + inn]
            t = MI_MATRIX
        if t == MI_MATRIX:
            arr = _parse_matrix(body, endian)
            if arr is not None:
                arrays.append(arr)
        pos = nxt
    return arrays

# MATLAB level-4 (v4) numeric precision codes (P digit) -> (MI type, bytes per value)
_V4_PRECISION = {0: (MI_DOUBLE, 8), 1: (MI_SINGLE, 4), 2: (MI_INT32, 4), 3: (MI_INT16, 2),
                 4: (MI_UINT16, 2), 5: (MI_UINT8, 1)}


def parse_mat4(data: bytes) -> list[MatArray]:
    """Return every numeric array in a little-endian MATLAB level-4 file.

    Chapman-Shaoxing/Ningbo .mat files are level 4: a 20-byte header
    (type, rows, cols, imaginary flag, name length), the name, then column-major data.
    Verified against real records: type 30 = int16 numeric, 12 x 5000, name 'val'.
    """
    arrays: list[MatArray] = []
    pos = 0
    while pos + 20 <= len(data):
        mtype, mrows, ncols, imagf, namlen = struct.unpack_from("<5i", data, pos)
        m, o, prec, t = mtype // 1000, (mtype // 100) % 10, (mtype // 10) % 10, mtype % 10
        if m != 0 or o != 0 or t != 0 or prec not in _V4_PRECISION or mrows < 0 or ncols < 0 \
                or not (0 < namlen < 256) or imagf not in (0, 1):
            raise MatFormatError("not a readable MATLAB level-4 matrix")
        mi, size = _V4_PRECISION[prec]
        start = pos + 20 + namlen
        n_bytes = mrows * ncols * size
        if start + n_bytes * (2 if imagf else 1) > len(data):
            raise MatFormatError("truncated level-4 matrix")
        name = data[pos + 20:start].split(b"\x00", 1)[0].decode("latin-1")
        arrays.append(MatArray(name=name, mx_class=0, dims=(mrows, ncols), mi_type=mi,
                               data=data[start:start + n_bytes]))
        pos = start + n_bytes * (2 if imagf else 1)
    if not arrays:
        raise MatFormatError("no level-4 matrix found")
    return arrays


def parse_mat(data: bytes) -> list[MatArray]:
    """Parse a MAT-file: level 5 first, then level 4."""
    try:
        return parse_mat5(data)
    except MatFormatError as exc5:
        try:
            return parse_mat4(data)
        except MatFormatError:
            raise exc5


def pick_signal(arrays: list[MatArray]) -> MatArray:
    """The array named 'val' if present, else the largest numeric array."""
    if not arrays:
        raise MatFormatError("no numeric array found")
    for a in arrays:
        if a.name == "val":
            return a
    return max(arrays, key=lambda a: len(a.data))


def hash_mat(data: bytes) -> dict[str, Any]:
    """Hash one MAT-file's signal.

    Returns dict(sha256, key, method, dims, mi_type).  ``key`` is the grouping
    key.  Falls back to hashing the bytes after the 128-byte header when the
    file cannot be parsed.
    """
    try:
        sig = pick_signal(parse_mat(data))
        digest = hashlib.sha256(sig.data).hexdigest()
        return {"sha256": digest, "key": (digest, sig.dims, sig.mi_type), "method": "int16_array"
                if sig.mi_type == MI_INT16 else f"{MI_NAMES.get(sig.mi_type, sig.mi_type)}_array",
                "dims": "x".join(map(str, sig.dims)), "mi_type": MI_NAMES.get(sig.mi_type, str(sig.mi_type))}
    except (MatFormatError, struct.error, ValueError):
        region = data[HEADER_BYTES:] if len(data) > HEADER_BYTES else data
        digest = hashlib.sha256(region).hexdigest()
        return {"sha256": digest, "key": (digest, None, None), "method": "raw_region", "dims": "", "mi_type": ""}


def inspect_sample(zip_path: str | Path) -> dict[str, Any]:
    """Describe the first .mat in a zip, for checking the format on real data."""
    with zipfile.ZipFile(zip_path) as zf:
        member = next(iter_members(zf, ".mat"), None)
        if member is None:
            return {"error": "no .mat member found"}
        data = zf.read(member)
    info: dict[str, Any] = {"member": member, "n_bytes": len(data), "header_text": data[:116].decode("latin-1", "replace").strip()}
    try:
        arrays = parse_mat(data)
        info["arrays"] = [{"name": a.name, "mx_class": a.mx_class, "dims": list(a.dims),
                           "stored_type": MI_NAMES.get(a.mi_type, a.mi_type), "n_bytes": len(a.data)} for a in arrays]
        info["signal_chosen"] = pick_signal(arrays).name
    except MatFormatError as exc:
        info["parse_error"] = str(exc)
    info["hash"] = {k: v for k, v in hash_mat(data).items() if k != "key"}
    return info


def _pairs(n: int) -> int:
    return n * (n - 1) // 2


def find_duplicates(zf: zipfile.ZipFile, limit: int | None = None, progress_every: int = 1000) -> tuple[
        dict[tuple, list[str]], dict[str, tuple[str, str]], Counter]:
    """Hash every .mat; return (key -> member list, member -> (sha256, method), method counts)."""
    groups: dict[tuple, list[str]] = defaultdict(list)
    methods: Counter[str] = Counter()
    sha_of: dict[str, tuple[str, str]] = {}
    n = 0
    for member in iter_members(zf, ".mat"):
        if limit is not None and n >= limit:
            break
        h = hash_mat(zf.read(member))
        groups[h["key"]].append(member)
        sha_of[member] = (h["sha256"], h["method"])
        methods[h["method"]] += 1
        n += 1
        if progress_every and n % progress_every == 0:
            print(f"[duplicates] {n} .mat files hashed", file=sys.stderr, flush=True)
    return groups, sha_of, methods


def summarise_groups(zf: zipfile.ZipFile, groups: dict[tuple, list[str]], sha_of: dict[str, tuple[str, str]],
                     methods: Counter, n_hashed: int, lm, writer) -> dict[str, Any]:
    """Write one CSV row per duplicated record and return the summary dict."""
    writer.writerow(["group_id", "record_id", "n_in_group", "signal_sha256", "hash_method",
                     "dx_codes", "label_class", "group_dx_conflict", "group_class_conflict"])
    dup_groups = sorted((sorted(v) for v in groups.values() if len(v) > 1), key=lambda v: v[0])
    n_pairs = n_pairs_dx = n_pairs_cls = n_grp_dx = n_grp_cls = n_missing_hdr = 0
    sizes: Counter[int] = Counter()
    for gi, members in enumerate(dup_groups, start=1):
        infos = []
        for m in members:
            hea = m[:-4] + ".hea"
            try:
                h = read_header(zf, hea)
                codes = h["dx_codes"]
                cls = classify_chapman(codes, lm)[0].label_class
                infos.append((frozenset(codes), codes, cls))
            except KeyError:
                n_missing_hdr += 1
                infos.append((None, [], "no_header"))
        dx_sets = Counter(i[0] for i in infos)
        cls_sets = Counter(i[2] for i in infos)
        dx_conflict, cls_conflict = len(dx_sets) > 1, len(cls_sets) > 1
        k = len(members)
        sizes[k] += 1
        n_pairs += _pairs(k)
        n_pairs_dx += _pairs(k) - sum(_pairs(c) for c in dx_sets.values())
        n_pairs_cls += _pairs(k) - sum(_pairs(c) for c in cls_sets.values())
        n_grp_dx += dx_conflict
        n_grp_cls += cls_conflict
        for m, (_, codes, cls) in zip(members, infos):
            writer.writerow([f"G{gi:05d}", stem(m), k, sha_of[m][0], sha_of[m][1], ";".join(codes), cls,
                             int(dx_conflict), int(cls_conflict)])
    return {
        "n_mat_files_hashed": n_hashed,
        "hash_method_counts": dict(methods),
        "n_duplicate_groups": len(dup_groups),
        "n_records_in_duplicate_groups": sum(len(g) for g in dup_groups),
        "n_duplicate_pairs": n_pairs,
        "group_size_distribution": {str(k): v for k, v in sorted(sizes.items())},
        "n_groups_with_conflicting_dx_sets": n_grp_dx,
        "n_pairs_with_conflicting_dx_sets": n_pairs_dx,
        "n_groups_with_conflicting_five_class_label": n_grp_cls,
        "n_pairs_with_conflicting_five_class_label": n_pairs_cls,
        "n_duplicate_members_without_header": n_missing_hdr,
        "conflict_definitions": "dx: member Dx code sets differ; five-class: label_class differs ('none' and 'multi' count as labels)",
        "register_expectation": "87 pairs, 43 conflicting (earlier count by another code base; this run is the Paper 5 count)",
        "nothing_dropped": True,
    }


def run_audit(zip_path: str | Path, out_dir: str | Path, label_map_path: str | Path | None = None,
              limit: int | None = None, seed: int = 0, runs_dir: str | Path = runlog.DEFAULT_RUNS_DIR,
              logs_dir: str | Path = runlog.DEFAULT_LOGS_DIR, hash_inputs: bool = True,
              argv: list[str] | None = None, progress_every: int = 1000) -> tuple[dict[str, Any], str]:
    """Run duplicate detection end to end; returns (summary, run_id)."""
    lm = load_label_map(label_map_path)
    run = runlog.start_run("p5.duplicates", argv, seed, [zip_path, label_map_path or DEFAULT_LABEL_MAP],
                           runs_dir, logs_dir, hash_inputs)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "chapman_duplicates.csv"
    sum_path = out / "chapman_duplicates_summary.json"
    try:
        with zipfile.ZipFile(zip_path) as zf:
            groups, sha_of, methods = find_duplicates(zf, limit, progress_every)
            with open(csv_path, "w", newline="", encoding="utf-8") as fh:
                summary = summarise_groups(zf, groups, sha_of, methods, sum(methods.values()), lm, csv.writer(fh))
        summary["limit_applied"] = limit
        summary["run_id"] = run.run_id
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, sort_keys=True)
            fh.write("\n")
        run.log_step(
            "chapman_exact_duplicate_detection",
            f"found {summary['n_duplicate_groups']} duplicate groups covering "
            f"{summary['n_records_in_duplicate_groups']} records ({summary['n_groups_with_conflicting_dx_sets']} "
            f"with conflicting Dx sets); detection only, no rows removed",
            summary["n_mat_files_hashed"], summary["n_mat_files_hashed"],
            "identical signals with conflicting labels cannot both be right; removal rule is a separate logged step",
            extra={"limit_applied": limit},
        )
        run.finish("ok", [csv_path, sum_path])
        return summary, run.run_id
    except Exception as exc:
        run.finish("failed", error=repr(exc))
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--chapman-zip", help="PhysioNet ecg-arrhythmia 1.0.0 zip")
    ap.add_argument("--sample-zip", help="zip to inspect the first real .mat from (format check; then exit)")
    ap.add_argument("--out-dir", default=str(runlog.REPO_ROOT / "manifests"))
    ap.add_argument("--label-map", default=None)
    ap.add_argument("--limit", type=int, default=None, help="hash only the first N .mat files (smoke test)")
    ap.add_argument("--progress-every", type=int, default=1000)
    ap.add_argument("--runs-dir", default=str(runlog.DEFAULT_RUNS_DIR))
    ap.add_argument("--logs-dir", default=str(runlog.DEFAULT_LOGS_DIR))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-input-hash", action="store_true", help="skip SHA-256 of the input zip (smoke tests only)")
    args = ap.parse_args(argv)
    if args.sample_zip:
        print(json.dumps(inspect_sample(args.sample_zip), indent=2))
        return 0
    if not args.chapman_zip:
        ap.error("--chapman-zip is required unless --sample-zip is given")
    summary, run_id = run_audit(args.chapman_zip, args.out_dir, args.label_map, args.limit, args.seed,
                                args.runs_dir, args.logs_dir, not args.no_input_hash,
                                sys.argv if argv is None else argv, args.progress_every)
    print(f"run {run_id}: hashed {summary['n_mat_files_hashed']}, groups={summary['n_duplicate_groups']}, "
          f"pairs={summary['n_duplicate_pairs']}, groups with conflicting Dx={summary['n_groups_with_conflicting_dx_sets']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
