"""PTB-XL manifest and audit.

Reads ``ptbxl_database.csv`` and ``scp_statements.csv`` straight from the
PTB-XL 1.0.3 zip (nothing is extracted) and writes:

* ``<out-dir>/ptbxl_manifest.csv``: ecg_id, patient_id, age, sex, strat_fold,
  split, label_class, n_rhythm_labels, excluded_other
* ``<out-dir>/ptbxl_summary.json``: counts per class per split, 'multi' and
  'none' counts, patients that appear in more than one fold (must be 0), and
  age / sex missingness.

Fold roles (pre-registration v0.4; the dataset's patient-level folds):
strat_fold 1-7 train, 8 tune (early stopping, hyperparameters, temperature
scaling), 9 rulefit (abstention thresholds), 10 test.  No record is dropped here; this is an audit.

Usage::

    PYTHONPATH=src python3 -m p5.audit_ptbxl --ptbxl-zip PATH.zip [--out-dir manifests]

Exit code 2 if any patient is found in more than one fold.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

from . import runlog
from .labels import DEFAULT_LABEL_MAP, MULTI, NONE, LabelMap, classify_ptbxl, load_label_map
from .zipio import find_member

MANIFEST_COLUMNS = [
    "ecg_id", "patient_id", "age", "sex", "strat_fold", "split",
    "label_class", "n_rhythm_labels", "excluded_other",
]
SPLITS = ("train", "tune", "rulefit", "test", "unassigned")


def split_for_fold(fold: float | int | None) -> str:
    """Map a strat_fold value to a role: train 1-7, tune 8, rulefit 9, test 10."""
    if fold is None or pd.isna(fold):
        return "unassigned"
    f = int(fold)
    if 1 <= f <= 7:
        return "train"
    if f == 8:
        return "tune"
    if f == 9:
        return "rulefit"
    if f == 10:
        return "test"
    return "unassigned"


def parse_scp_codes(text: Any) -> tuple[list[str], bool]:
    """Parse the python-literal dict string in ``scp_codes``.

    Returns (list of statement codes, ok).  ``ast.literal_eval`` is safe: it
    accepts literals only.  An unparsable or missing value gives ([], False).
    """
    if not isinstance(text, str):
        return [], False
    try:
        d = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return [], False
    if not isinstance(d, dict):
        return [], False
    return [str(k) for k in d.keys()], True


def patients_in_multiple_folds(df: pd.DataFrame) -> dict[str, list[int]]:
    """Patients whose records fall in more than one strat_fold.

    Records with a missing patient_id or fold are ignored (reported
    separately).  Returns {patient_id: sorted folds}.
    """
    sub = df.dropna(subset=["patient_id", "strat_fold"])
    nun = sub.groupby("patient_id")["strat_fold"].nunique()
    bad = nun[nun > 1].index
    out: dict[str, list[int]] = {}
    for pid in bad:
        folds = sorted(int(x) for x in sub.loc[sub["patient_id"] == pid, "strat_fold"].unique())
        out[str(int(pid)) if float(pid).is_integer() else str(pid)] = folds
    return out


def build_manifest(db: pd.DataFrame, statements: pd.DataFrame, lm: LabelMap) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build the manifest frame and the summary dict from the two raw tables."""
    if "rhythm" not in statements.columns:
        raise ValueError("scp_statements.csv has no 'rhythm' column")
    rhythm_set = {str(i) for i, v in statements["rhythm"].items() if pd.notna(v) and float(v) == 1.0}
    missing = [s for s in lm.ptbxl_statement_to_class if s not in rhythm_set]
    if missing:
        raise ValueError(f"mapped statements not flagged as rhythm in scp_statements.csv: {missing}")

    classes: list[str] = []
    n_rhythm: list[int] = []
    excl: list[bool] = []
    parse_failures = 0
    rhythm_code_counts: Counter[str] = Counter()
    for text in db["scp_codes"]:
        codes, ok = parse_scp_codes(text)
        parse_failures += 0 if ok else 1
        cls, n = classify_ptbxl(codes, rhythm_set, lm)
        classes.append(cls.label_class)
        n_rhythm.append(n)
        excl.append(cls.excluded_other)
        rhythm_code_counts.update(set(c for c in codes if c in rhythm_set))

    man = pd.DataFrame({
        "ecg_id": db["ecg_id"].astype("Int64"),
        "patient_id": pd.to_numeric(db["patient_id"], errors="coerce").astype("Int64"),
        "age": pd.to_numeric(db["age"], errors="coerce"),
        # PTB-XL documentation: sex 0 = male, 1 = female.
        "sex": pd.to_numeric(db["sex"], errors="coerce").map({0.0: "M", 1.0: "F"}),
        "strat_fold": pd.to_numeric(db["strat_fold"], errors="coerce").astype("Int64"),
    })
    man["split"] = [split_for_fold(f) for f in man["strat_fold"]]
    man["label_class"] = classes
    man["n_rhythm_labels"] = n_rhythm
    man["excluded_other"] = excl
    man = man[MANIFEST_COLUMNS]

    n = len(man)
    class_order = list(lm.classes) + [MULTI, NONE]
    per_split = {
        s: {c: int(((man["split"] == s) & (man["label_class"] == c)).sum()) for c in class_order}
        for s in SPLITS
    }
    totals = {c: int((man["label_class"] == c).sum()) for c in class_order}
    multi_fold = patients_in_multiple_folds(man)
    age = man["age"]
    summary: dict[str, Any] = {
        "label_map_version": lm.version,
        "n_records": n,
        "n_patients": int(man["patient_id"].nunique()),
        "split_rule": "strat_fold 1-7 train, 8 tune, 9 rulefit, 10 test",
        "counts_per_class_per_split": per_split,
        "counts_per_class_total": totals,
        "n_multi": totals[MULTI],
        "n_none": totals[NONE],
        "n_multi_per_split": {s: per_split[s][MULTI] for s in SPLITS},
        "n_none_per_split": {s: per_split[s][NONE] for s in SPLITS},
        "n_records_with_any_rhythm_statement": int((man["n_rhythm_labels"] > 0).sum()),
        "n_rhythm_labels_distribution": {str(k): int(v) for k, v in sorted(Counter(n_rhythm).items())},
        "rhythm_statement_record_counts": dict(sorted(rhythm_code_counts.items())),
        "n_excluded_other_flagged": int(man["excluded_other"].sum()),
        "excluded_other_note": "atrial flutter (AFLT) is not mapped to any class",
        "scp_codes_parse_failures": parse_failures,
        "patients_in_more_than_one_fold": len(multi_fold),
        "patients_in_more_than_one_fold_examples": dict(list(multi_fold.items())[:20]),
        "fold_integrity_ok": len(multi_fold) == 0,
        "records_missing_patient_id": int(man["patient_id"].isna().sum()),
        "records_missing_strat_fold": int(man["strat_fold"].isna().sum()),
        "age_missing": int(age.isna().sum()),
        "age_missing_fraction": float(age.isna().mean()) if n else None,
        "age_outside_0_120": int(((age < 0) | (age > 120)).sum()),
        "age_outside_0_120_note": "counted, not altered; decide handling in the pre-registration",
        "sex_missing": int(man["sex"].isna().sum()),
        "sex_missing_fraction": float(man["sex"].isna().mean()) if n else None,
        "sex_counts": {str(k): int(v) for k, v in man["sex"].value_counts(dropna=True).items()},
    }
    return man, summary


def run_audit(zip_path: str | Path, out_dir: str | Path, label_map_path: str | Path | None = None,
              seed: int = 0, runs_dir: str | Path = runlog.DEFAULT_RUNS_DIR,
              logs_dir: str | Path = runlog.DEFAULT_LOGS_DIR, hash_inputs: bool = True,
              argv: list[str] | None = None) -> tuple[dict[str, Any], str]:
    """Run the PTB-XL audit end to end; returns (summary, run_id)."""
    lm = load_label_map(label_map_path)
    run = runlog.start_run("p5.audit_ptbxl", argv, seed, [zip_path, label_map_path or DEFAULT_LABEL_MAP],
                           runs_dir, logs_dir, hash_inputs)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            with zf.open(find_member(zf, "ptbxl_database.csv")) as fh:
                db = pd.read_csv(fh, usecols=["ecg_id", "patient_id", "age", "sex", "scp_codes", "strat_fold"])
            with zf.open(find_member(zf, "scp_statements.csv")) as fh:
                statements = pd.read_csv(fh, index_col=0)
        man, summary = build_manifest(db, statements, lm)
        man_path = out / "ptbxl_manifest.csv"
        sum_path = out / "ptbxl_summary.json"
        man.to_csv(man_path, index=False)
        summary["run_id"] = run.run_id
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, sort_keys=True)
            fh.write("\n")
        run.log_step(
            "ptbxl_label_assignment",
            f"assigned label_class; {summary['n_multi']} multi, {summary['n_none']} none, "
            f"{summary['n_excluded_other_flagged']} flagged atrial flutter; no rows removed",
            int(len(db)), len(man),
            "audit only: exclusions (multi, none) are decided after the co-occurrence check, not here",
        )
        run.log_step(
            "ptbxl_fold_integrity_check",
            f"{summary['patients_in_more_than_one_fold']} patients found in more than one fold; no rows changed",
            len(man), len(man), "splits must be by patient; the count must be 0",
        )
        run.finish("ok", [man_path, sum_path])
        return summary, run.run_id
    except Exception as exc:  # record the failure, then re-raise
        run.finish("failed", error=repr(exc))
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ptbxl-zip", required=True, help="PTB-XL 1.0.3 zip")
    ap.add_argument("--out-dir", default=str(runlog.REPO_ROOT / "manifests"))
    ap.add_argument("--label-map", default=None, help="label map JSON (default configs/label_map_v0.1.json)")
    ap.add_argument("--runs-dir", default=str(runlog.DEFAULT_RUNS_DIR))
    ap.add_argument("--logs-dir", default=str(runlog.DEFAULT_LOGS_DIR))
    ap.add_argument("--seed", type=int, default=0, help="recorded in run.json (the audit is deterministic)")
    ap.add_argument("--no-input-hash", action="store_true", help="skip SHA-256 of the input zip (smoke tests only)")
    args = ap.parse_args(argv)
    summary, run_id = run_audit(args.ptbxl_zip, args.out_dir, args.label_map, args.seed, args.runs_dir,
                                args.logs_dir, not args.no_input_hash, sys.argv if argv is None else argv)
    print(f"run {run_id}: {summary['n_records']} records, {summary['n_patients']} patients, "
          f"multi={summary['n_multi']}, none={summary['n_none']}, "
          f"patients in >1 fold={summary['patients_in_more_than_one_fold']}")
    if not summary["fold_integrity_ok"]:
        print("WARNING: patient-level fold integrity violated", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
