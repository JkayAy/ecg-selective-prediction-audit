"""Chapman-Shaoxing/Ningbo manifest and audit (headers only).

Parses every ``.hea`` file inside the PhysioNet 'ecg-arrhythmia' 1.0.0 zip,
streaming member by member (the ``.mat`` signals are not read here and nothing
is extracted).  Writes:

* ``<out-dir>/chapman_manifest.csv``: record_id, age, sex, dx_codes
  (';'-separated SNOMED-CT codes), label_class, n_rhythm_labels, n_samples, fs,
  excluded_other
* ``<out-dir>/chapman_summary.json``: class counts, multi-label counts, none
  count, flutter count, age / sex missingness, number of distinct SNOMED codes.

There are no patient IDs in this dataset, so patient-level splitting cannot be
verified from the headers; that is a limitation to state, not something this
script can fix.

Header format assumed (WFDB): first line ``name n_leads fs n_samples ...``;
comment lines ``#Age: 59``, ``#Sex: Female``, ``#Dx: 426783006,164890007``.
Missing values appear as ``NaN`` or an empty value and become empty fields.

Usage::

    PYTHONPATH=src python3 -m p5.audit_chapman --chapman-zip PATH.zip [--out-dir manifests]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

from . import runlog
from .labels import DEFAULT_LABEL_MAP, MULTI, NONE, LabelMap, classify_chapman, load_label_map
from .zipio import find_member_optional, iter_members, stem

MANIFEST_COLUMNS = [
    "record_id", "age", "sex", "dx_codes", "label_class", "n_rhythm_labels",
    "n_samples", "fs", "excluded_other",
]
EXPECTED_DISTINCT_CODES = 94  # from the dataset register; to be confirmed by this run


def _to_float(text: str | None) -> float | None:
    """Parse a number; 'NaN', empty or junk gives None."""
    if text is None:
        return None
    t = text.strip()
    if not t or t.lower() in {"nan", "none", "null", "na", "n/a"}:
        return None
    try:
        v = float(t)
    except ValueError:
        return None
    return None if v != v else v


def _to_int(text: str | None) -> int | None:
    v = _to_float(text)
    return int(v) if v is not None else None


def parse_header(text: str) -> dict[str, Any]:
    """Parse one WFDB header (as text) into a dict.

    Keys: record_name, fs, n_samples, age (float or None), sex ('M', 'F' or
    None), sex_raw, dx_codes (list of str, original order, may be empty).
    Never raises on missing age, sex or Dx.
    """
    lines = text.splitlines()
    first = next((ln for ln in lines if ln.strip() and not ln.startswith("#")), "")
    tok = first.split()
    fs = _to_float(tok[2].split("/")[0]) if len(tok) > 2 else None
    n_samples = _to_int(tok[3]) if len(tok) > 3 else None
    age = None
    sex_raw = None
    dx: list[str] = []
    for ln in lines:
        if not ln.startswith("#"):
            continue
        body = ln[1:].strip()
        key, sep, val = body.partition(":")
        if not sep:
            continue
        key = key.strip().lower()
        val = val.strip()
        if key == "age":
            age = _to_float(val)
        elif key == "sex":
            sex_raw = val
        elif key in {"dx", "diagnosis", "diagnoses"}:
            dx = [c.strip() for c in val.split(",") if c.strip()]
    sl = (sex_raw or "").strip().lower()
    sex = "M" if sl in {"male", "m"} else "F" if sl in {"female", "f"} else None
    return {
        "record_name": tok[0] if tok else "",
        "fs": fs,
        "n_samples": n_samples,
        "age": age,
        "sex": sex,
        "sex_raw": sex_raw,
        "dx_codes": dx,
    }


def read_header(zf: zipfile.ZipFile, member: str) -> dict[str, Any]:
    """Read and parse one header member from the zip."""
    with zf.open(member) as fh:
        return parse_header(fh.read().decode("utf-8", errors="replace"))


def _fmt(v: float | int | None) -> str:
    if v is None:
        return ""
    return str(int(v)) if float(v).is_integer() else str(v)


def audit_zip(zf: zipfile.ZipFile, lm: LabelMap, manifest_fh, limit: int | None = None,
              progress_every: int = 5000) -> dict[str, Any]:
    """Stream every .hea in ``zf``, write manifest rows, return the summary."""
    writer = csv.writer(manifest_fh)
    writer.writerow(MANIFEST_COLUMNS)

    classes: Counter[str] = Counter()
    code_counts: Counter[str] = Counter()
    pair_counts: Counter[str] = Counter()
    sex_raw_counts: Counter[str] = Counter()
    id_seen: Counter[str] = Counter()
    n = n_age_missing = n_sex_missing = n_flutter = n_excl_with_class = 0
    n_multi_dx = n_no_dx = n_age_odd = n_bad_header = 0
    for member in iter_members(zf, ".hea"):
        if limit is not None and n >= limit:
            break
        h = read_header(zf, member)
        rid = stem(member)
        id_seen[rid] += 1
        codes = h["dx_codes"]
        cls, n_rhythm = classify_chapman(codes, lm)
        n += 1
        classes[cls.label_class] += 1
        code_counts.update(set(codes))
        n_no_dx += 0 if codes else 1
        n_multi_dx += 1 if len(set(codes)) > 1 else 0
        if cls.excluded_other:
            n_flutter += 1
            n_excl_with_class += 1 if cls.label_class != NONE else 0
        if len(cls.five_class_hits) > 1:
            for a, b in combinations(cls.five_class_hits, 2):
                pair_counts[f"{a}+{b}"] += 1
        n_age_missing += 1 if h["age"] is None else 0
        n_age_odd += 1 if (h["age"] is not None and not 0 <= h["age"] <= 120) else 0
        n_sex_missing += 1 if h["sex"] is None else 0
        sex_raw_counts[h["sex_raw"] if h["sex_raw"] is not None else "<absent>"] += 1
        n_bad_header += 1 if (h["n_samples"] is None or h["fs"] is None) else 0
        writer.writerow([
            rid, _fmt(h["age"]), h["sex"] or "", ";".join(codes), cls.label_class, n_rhythm,
            _fmt(h["n_samples"]), _fmt(h["fs"]), int(cls.excluded_other),
        ])
        if progress_every and n % progress_every == 0:
            print(f"[audit_chapman] {n} headers parsed", file=sys.stderr, flush=True)

    # Optional provenance items: condition-names file and RECORDS file.
    names_member = find_member_optional(zf, "ConditionNames_SNOMED-CT.csv")
    codes_without_name: list[str] | None = None
    if names_member:
        named = _read_named_codes(zf, names_member)
        codes_without_name = sorted(c for c in code_counts if c not in named)
    records_member = find_member_optional(zf, "RECORDS")
    records_info: dict[str, Any] | None = None
    if records_member:
        with zf.open(records_member) as fh:
            listed = {stem(ln.strip()) for ln in fh.read().decode("utf-8", "replace").splitlines() if ln.strip()}
        records_info = {"n_listed": len(listed), "n_listed_not_in_headers_seen": len(listed - set(id_seen))}

    class_order = list(lm.classes) + [MULTI, NONE]
    return {
        "label_map_version": lm.version,
        "n_records": n,
        "limit_applied": limit,
        "class_counts": {c: int(classes.get(c, 0)) for c in class_order},
        "n_multi_rhythm_class": int(classes.get(MULTI, 0)),
        "n_multi_rhythm_class_note": "records carrying more than one of the five classes",
        "rhythm_class_pair_counts": dict(sorted(pair_counts.items())),
        "n_records_more_than_one_dx_code": n_multi_dx,
        "n_records_more_than_one_dx_code_note": "any two or more distinct Dx codes, rhythm or not",
        "n_none": int(classes.get(NONE, 0)),
        "n_records_no_dx": n_no_dx,
        "n_flutter_164890007": n_flutter,
        "n_flutter_with_a_class_assigned": n_excl_with_class,
        "n_distinct_snomed_codes": len(code_counts),
        "expected_distinct_snomed_codes": EXPECTED_DISTINCT_CODES,
        "distinct_code_count_matches_expected": len(code_counts) == EXPECTED_DISTINCT_CODES,
        "snomed_code_record_counts": dict(sorted(code_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "snomed_codes_without_name_in_condition_names_file": codes_without_name,
        "records_file": records_info,
        "age_missing": n_age_missing,
        "age_missing_fraction": n_age_missing / n if n else None,
        "age_outside_0_120": n_age_odd,
        "sex_missing": n_sex_missing,
        "sex_missing_fraction": n_sex_missing / n if n else None,
        "sex_raw_value_counts": dict(sorted(sex_raw_counts.items())),
        "n_missing_fs_or_n_samples": n_bad_header,
        "duplicate_record_ids": sorted(r for r, c in id_seen.items() if c > 1)[:20],
        "n_duplicate_record_ids": sum(1 for c in id_seen.values() if c > 1),
        "patient_ids_available": False,
    }


def _read_named_codes(zf: zipfile.ZipFile, member: str) -> set[str]:
    """SNOMED codes that have a row in the condition-names CSV (column found by name)."""
    with zf.open(member) as fh:
        reader = csv.reader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"))
        header = next(reader, [])
        col = next((i for i, h in enumerate(header) if "snomed" in h.lower()), None)
        if col is None:
            return set()
        return {row[col].strip() for row in reader if len(row) > col and row[col].strip()}


def run_audit(zip_path: str | Path, out_dir: str | Path, label_map_path: str | Path | None = None,
              limit: int | None = None, seed: int = 0, runs_dir: str | Path = runlog.DEFAULT_RUNS_DIR,
              logs_dir: str | Path = runlog.DEFAULT_LOGS_DIR, hash_inputs: bool = True,
              argv: list[str] | None = None) -> tuple[dict[str, Any], str]:
    """Run the Chapman header audit end to end; returns (summary, run_id)."""
    lm = load_label_map(label_map_path)
    run = runlog.start_run("p5.audit_chapman", argv, seed, [zip_path, label_map_path or DEFAULT_LABEL_MAP],
                           runs_dir, logs_dir, hash_inputs)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    man_path = out / "chapman_manifest.csv"
    sum_path = out / "chapman_summary.json"
    try:
        with zipfile.ZipFile(zip_path) as zf, open(man_path, "w", newline="", encoding="utf-8") as fh:
            summary = audit_zip(zf, lm, fh, limit)
        summary["run_id"] = run.run_id
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, sort_keys=True)
            fh.write("\n")
        run.log_step(
            "chapman_label_assignment",
            f"assigned label_class from #Dx codes; {summary['n_multi_rhythm_class']} multi, {summary['n_none']} none, "
            f"{summary['n_flutter_164890007']} carry atrial flutter (not mapped); no rows removed",
            summary["n_records"], summary["n_records"],
            "audit only: exclusions are decided after the co-occurrence check, not here",
            extra={"limit_applied": limit},
        )
        run.finish("ok", [man_path, sum_path])
        return summary, run.run_id
    except Exception as exc:
        run.finish("failed", error=repr(exc))
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--chapman-zip", required=True, help="PhysioNet ecg-arrhythmia 1.0.0 zip")
    ap.add_argument("--out-dir", default=str(runlog.REPO_ROOT / "manifests"))
    ap.add_argument("--label-map", default=None)
    ap.add_argument("--limit", type=int, default=None, help="parse only the first N headers (smoke test)")
    ap.add_argument("--runs-dir", default=str(runlog.DEFAULT_RUNS_DIR))
    ap.add_argument("--logs-dir", default=str(runlog.DEFAULT_LOGS_DIR))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-input-hash", action="store_true", help="skip SHA-256 of the input zip (smoke tests only)")
    args = ap.parse_args(argv)
    summary, run_id = run_audit(args.chapman_zip, args.out_dir, args.label_map, args.limit, args.seed,
                                args.runs_dir, args.logs_dir, not args.no_input_hash,
                                sys.argv if argv is None else argv)
    print(f"run {run_id}: {summary['n_records']} records, multi={summary['n_multi_rhythm_class']}, "
          f"none={summary['n_none']}, flutter={summary['n_flutter_164890007']}, "
          f"distinct SNOMED codes={summary['n_distinct_snomed_codes']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
