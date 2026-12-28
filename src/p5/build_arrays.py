"""Build preprocessed signal arrays for each split (pre-registration v1.0 sections 5 to 7).

Closed set: records whose ``label_class`` is one of the five classes (multi and
none are not scored). Chapman: both copies of every identical-signal pair are
removed (manifests/chapman_duplicates.csv). Output per split, under ``--out``
(default ``data/arrays``, git-ignored):

    <split>.npz  with  x (N, 12, 1000) float32, y (N,) int64 (-1 when not one of the five classes), record_id (N,), patient_id (N,)

Splits: ptbxl_train, ptbxl_tune, ptbxl_rulefit, ptbxl_test, chapman. Building an
array is not inference; ``p5.splits.load_split`` enforces the lock before
fold-10 or Chapman arrays reach a model.

Every exclusion (unreadable record, non-finite samples) and every flat lead is
written to the provenance log with counts.

    PYTHONPATH=src python3 -m p5.build_arrays --ptbxl-zip P.zip --chapman-zip C.zip --splits ptbxl_train ptbxl_tune
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import runlog
from .config import REPO_ROOT, load_config
from .signals import SignalError, preprocess, read_chapman, read_ptbxl
from .zipio import iter_members, stem

PTBXL_SPLITS = {"ptbxl_train": "train", "ptbxl_tune": "tune", "ptbxl_rulefit": "rulefit", "ptbxl_test": "test"}
ALL_SPLITS = list(PTBXL_SPLITS) + ["chapman", "chapman_other"]


def ptbxl_table(manifest: pd.DataFrame, classes: list[str], split: str) -> pd.DataFrame:
    m = manifest[(manifest["split"] == split) & manifest["label_class"].isin(classes)].copy()
    m["record_id"] = m["ecg_id"].astype(int).astype(str)
    m["patient_id"] = m["patient_id"].astype(float).astype(int).astype(str)
    return m.sort_values("ecg_id")[["record_id", "patient_id", "label_class"]].reset_index(drop=True)


def chapman_table(manifest: pd.DataFrame, dups: pd.DataFrame, classes: list[str]) -> pd.DataFrame:
    dup_ids = set(dups["record_id"].astype(str))
    m = manifest.copy()
    m["record_id"] = m["record_id"].astype(str)
    m = m[m["label_class"].isin(classes) & ~m["record_id"].isin(dup_ids)].copy()
    # No patient IDs in Chapman: each record is its own unit (repeat-recording CHECK open).
    m["patient_id"] = m["record_id"]
    return m.sort_values("record_id")[["record_id", "patient_id", "label_class"]].reset_index(drop=True)


def chapman_other_table(manifest: pd.DataFrame, dups: pd.DataFrame, classes: list[str]) -> pd.DataFrame:
    """Every Chapman record not in the primary array: multi, none, and both copies of duplicate pairs."""
    dup_ids = set(dups["record_id"].astype(str))
    m = manifest.copy()
    m["record_id"] = m["record_id"].astype(str)
    primary = m["label_class"].isin(classes) & ~m["record_id"].isin(dup_ids)
    m = m[~primary].copy()
    m["patient_id"] = m["record_id"]
    m["in_duplicate_pair"] = m["record_id"].isin(dup_ids)
    m["dx_codes"] = m["dx_codes"].fillna("").astype(str)
    return m.sort_values("record_id")[["record_id", "patient_id", "label_class", "dx_codes", "in_duplicate_pair"]].reset_index(drop=True)


def _index(zf: zipfile.ZipFile, suffixes: tuple[str, ...], must_contain: str | None = None) -> dict[str, dict[str, str]]:
    idx: dict[str, dict[str, str]] = {}
    for suf in suffixes:
        for m in iter_members(zf, suf):
            if must_contain and must_contain not in m:
                continue
            idx.setdefault(stem(m), {})[suf] = m
    return idx


def build(table: pd.DataFrame, zf: zipfile.ZipFile, dataset: str, cfg, run) -> dict:
    classes = cfg["data"]["classes"]
    eps = cfg["preprocessing"]["zscore_eps"]
    if dataset == "ptbxl":
        idx = _index(zf, (".hea", ".dat"), "/records100/")
        key = lambda rid: f"{int(rid):05d}_lr"  # noqa: E731
        reader, second = read_ptbxl, ".dat"
    else:
        idx = _index(zf, (".hea", ".mat"))
        key = lambda rid: rid  # noqa: E731
        reader, second = read_chapman, ".mat"
    xs, ys, rids, pids = [], [], [], []
    failed: list[tuple[str, str]] = []
    extra_lab: list[str] = []
    extra_dx: list[str] = []
    extra_dup: list[bool] = []
    flat_records = flat_leads = 0
    for r in table.itertuples(index=False):
        ent = idx.get(key(r.record_id), {})
        if ".hea" not in ent or second not in ent:
            failed.append((r.record_id, "missing in zip"))
            continue
        try:
            hea = zf.read(ent[".hea"]).decode("utf-8", errors="replace")
            pre = preprocess(reader(hea, zf.read(ent[second])), cfg["data"]["fs_hz"], cfg["data"]["n_samples"], eps)
        except SignalError as exc:
            failed.append((r.record_id, str(exc)[:120]))
            continue
        if pre.flat_leads:
            flat_records += 1
            flat_leads += pre.flat_leads
        xs.append(pre.x)
        ys.append(classes.index(r.label_class) if r.label_class in classes else -1)
        extra_lab.append(r.label_class)
        extra_dx.append(getattr(r, "dx_codes", ""))
        extra_dup.append(bool(getattr(r, "in_duplicate_pair", False)))
        rids.append(r.record_id)
        pids.append(r.patient_id)
    out = {
        "x": np.stack(xs) if xs else np.zeros((0, 12, cfg["data"]["n_samples"]), np.float32),
        "y": np.asarray(ys, dtype=np.int64),
        "record_id": np.asarray(rids),
        "patient_id": np.asarray(pids),
    }
    if "dx_codes" in table.columns:  # chapman_other keeps labels and Dx codes for S1 and the sensitivities
        out["label_class"] = np.asarray(extra_lab)
        out["dx_codes"] = np.asarray(extra_dx)
        out["in_duplicate_pair"] = np.asarray(extra_dup, dtype=bool)
    return {"arrays": out, "n_in": len(table), "n_out": len(xs), "failed": failed,
            "flat_records": flat_records, "flat_leads": flat_leads}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ptbxl-zip")
    ap.add_argument("--chapman-zip")
    ap.add_argument("--manifests", default=str(REPO_ROOT / "manifests"))
    ap.add_argument("--out", default=str(REPO_ROOT / "data" / "arrays"))
    ap.add_argument("--splits", nargs="+", choices=ALL_SPLITS, required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--runs-dir", default=None)
    ap.add_argument("--logs-dir", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    md, out = Path(a.manifests), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inputs = [md / "ptbxl_manifest.csv", md / "chapman_manifest.csv", md / "chapman_duplicates.csv", cfg.path]
    kw = {k: v for k, v in (("runs_dir", a.runs_dir), ("logs_dir", a.logs_dir)) if v}
    run = runlog.start_run("p5.build_arrays", argv=sys.argv if argv is None else argv, input_files=inputs, **kw)
    outputs, summary = [], {}
    try:
        for split in a.splits:
            if split == "chapman_other":
                if not a.chapman_zip:
                    raise SystemExit("--chapman-zip needed")
                table = chapman_other_table(pd.read_csv(md / "chapman_manifest.csv", dtype={"record_id": str}),
                                            pd.read_csv(md / "chapman_duplicates.csv", dtype={"record_id": str}),
                                            cfg["data"]["classes"])
                zpath, ds = a.chapman_zip, "chapman"
            elif split == "chapman":
                if not a.chapman_zip:
                    raise SystemExit("--chapman-zip needed")
                table = chapman_table(pd.read_csv(md / "chapman_manifest.csv", dtype={"record_id": str}),
                                      pd.read_csv(md / "chapman_duplicates.csv", dtype={"record_id": str}),
                                      cfg["data"]["classes"])
                zpath, ds = a.chapman_zip, "chapman"
            else:
                if not a.ptbxl_zip:
                    raise SystemExit("--ptbxl-zip needed")
                table = ptbxl_table(pd.read_csv(md / "ptbxl_manifest.csv"), cfg["data"]["classes"], PTBXL_SPLITS[split])
                zpath, ds = a.ptbxl_zip, "ptbxl"
            with zipfile.ZipFile(zpath) as zf:
                res = build(table, zf, ds, cfg, run)
            f = out / f"{split}.npz"
            np.savez(f, **res["arrays"])
            outputs.append(f)
            run.log_step(f"build_{split}", "records not readable or with non-finite samples excluded",
                         res["n_in"], res["n_out"], "signal cannot be preprocessed (prereg s7)",
                         extra={"failed_examples": res["failed"][:20]})
            run.log_step(f"flat_leads_{split}", "leads with std < eps set to zero (records kept)",
                         res["n_out"], res["n_out"], "config preprocessing.flat_lead_policy",
                         extra={"records_with_flat_leads": res["flat_records"], "flat_leads": res["flat_leads"]})
            summary[split] = {k: res[k] for k in ("n_in", "n_out", "flat_records", "flat_leads")}
            summary[split]["n_failed"] = len(res["failed"])
            print(split, summary[split], flush=True)
        run.record["summary"] = summary
        run.record["config_sha256"] = cfg.file_sha256
        run.finish("ok", outputs=outputs)
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
