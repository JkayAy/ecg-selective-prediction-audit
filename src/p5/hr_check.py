"""Heart-rate sanity check of rhythm labels in Chapman-Shaoxing/Ningbo and PTB-XL.

AUDIT ONLY.  Tests whether the rhythm label classes (SR, SB, ST, SA, AFIB, plus
Chapman records coded atrial flutter 164890007 that map to none of the five
classes, plus other label-none Chapman records) are consistent with a measured
ventricular rate (SB < 60, SR 60-100, ST > 100 bpm).  Nothing is relabelled or
dropped here; the output informs a separate, logged decision.

Method (a CRUDE detector, validated only on synthetic signals)
---------------------------------------------------------------
1. Lead II (Chapman: row 1 of the 12 x 5000 array, fs 500 Hz; PTB-XL records100:
   channel 1, fs 100 Hz).  Amplitudes are never converted to mV; only relative
   amplitude is used, so the units do not matter.
2. Baseline removal: subtract a 0.5 s moving average (a high-pass), then a 30 ms
   moving average (a crude low-pass).
3. First difference, squared, then moving-window integration over 150 ms.
4. Threshold = 0.5 * 95th percentile of the integrated signal.  Peaks are accepted
   greedily from the tallest down, with a 250 ms refractory period.
5. Heart rate = 60 / median(RR).  Also reported: n_peaks, RR coefficient of
   variation (std/mean).  quality_ok = n_peaks >= 4 and rr_cv <= 0.4.

Known limits: no QRS template or T-wave discrimination, so T waves, pacing
spikes, noise bursts and large P waves can be counted (HR too high) and small
QRS complexes missed (HR too low, or RR irregular).  Irregular rhythms (AFIB, SA)
have a high RR variance by nature, so the quality flag removes a biased subset of
them.  The median RR of ~10 s records is itself noisy.  Treat results as a
sanity check on gross label/rate disagreement, not as a reference heart rate.

Usage::

    PYTHONPATH=src python3 -m p5.hr_check --chapman-zip A.zip --ptbxl-zip B.zip \\
        [--manifests-dir manifests] [--n 400] [--seed 0] [--limit 20] [--no-input-hash]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import runlog
from .duplicates import MatFormatError, parse_mat, pick_signal
from .zipio import iter_members, stem

CLASSES = ["SR", "SB", "ST", "SA", "AFIB"]
GROUP_FLUTTER = "none_flutter"
GROUP_NONE_OTHER = "none_nonflutter"
FLUTTER_CODE = "164890007"
CSV_COLUMNS = ["dataset", "record_id", "label_class", "hr_bpm", "n_peaks", "rr_cv", "quality_ok"]

BASELINE_S = 0.5
SMOOTH_S = 0.03
INTEGRATION_S = 0.15
REFRACTORY_S = 0.25
THRESH_FRACTION = 0.5
MIN_PEAKS = 4
MAX_RR_CV = 0.4


# ---------------------------------------------------------------- detector

def _moving_mean(x: np.ndarray, width: int) -> np.ndarray:
    """Centred moving average with edge padding (same length as x)."""
    width = max(1, int(width))
    pad_l, pad_r = width // 2, width - 1 - width // 2
    xp = np.pad(x, (pad_l, pad_r), mode="edge")
    c = np.concatenate([[0.0], np.cumsum(xp, dtype=np.float64)])
    return (c[width:] - c[:-width]) / width


def detect_r_peaks(x: np.ndarray, fs: float) -> np.ndarray:
    """Sample indices of detected R peaks (crude energy detector; see module doc)."""
    x = np.asarray(x, dtype=np.float64)
    if x.size < int(fs) or not np.all(np.isfinite(x)):
        return np.array([], dtype=int)
    x = x - _moving_mean(x, round(BASELINE_S * fs))
    x = _moving_mean(x, round(SMOOTH_S * fs))  # crude low-pass against white noise
    d = np.diff(x, prepend=x[0])
    integ = _moving_mean(d * d, round(INTEGRATION_S * fs))
    top = np.percentile(integ, 95)
    if not top > 0:
        return np.array([], dtype=int)
    thr = THRESH_FRACTION * top
    cand = np.flatnonzero(integ > thr)
    if cand.size == 0:
        return np.array([], dtype=int)
    refr = max(1, round(REFRACTORY_S * fs))
    accepted: list[int] = []
    for i in cand[np.argsort(-integ[cand], kind="stable")]:
        if all(abs(i - a) >= refr for a in accepted):
            accepted.append(int(i))
    return np.array(sorted(accepted), dtype=int)


def heart_rate(x: np.ndarray, fs: float) -> dict[str, Any]:
    """Heart rate and quality summary for one lead."""
    peaks = detect_r_peaks(x, fs)
    n = int(peaks.size)
    if n < 2:
        return {"hr_bpm": float("nan"), "n_peaks": n, "rr_cv": float("nan"), "quality_ok": False}
    rr = np.diff(peaks) / fs
    hr = 60.0 / float(np.median(rr))
    cv = float(np.std(rr) / np.mean(rr))
    ok = bool(n >= MIN_PEAKS and cv <= MAX_RR_CV)
    return {"hr_bpm": hr, "n_peaks": n, "rr_cv": cv, "quality_ok": ok}


# ---------------------------------------------------------------- readers

def parse_wfdb_header(text: str) -> dict[str, Any]:
    """Minimal WFDB header parse: nsig, fs, n_samples, per-signal format/gain/name."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    first = lines[0].split()
    nsig, fs, nsamp = int(first[1]), float(first[2].split("/")[0]), int(first[3])
    sigs = []
    for ln in lines[1:1 + nsig]:
        t = ln.split()
        fmt = int(t[1].split("x")[0].split(":")[0].split("+")[0])
        gain = float(t[2].split("(")[0].split("/")[0]) if len(t) > 2 else float("nan")
        sigs.append({"file": t[0], "format": fmt, "gain": gain, "name": t[-1]})
    return {"nsig": nsig, "fs": fs, "n_samples": nsamp, "signals": sigs}


def read_wfdb16(hea_text: str, dat: bytes, channel: int = 1) -> tuple[float, np.ndarray]:
    """Read one channel of a WFDB format-16 (little-endian int16, interleaved) record."""
    h = parse_wfdb_header(hea_text)
    if any(s["format"] != 16 for s in h["signals"]):
        raise ValueError("only WFDB format 16 is supported")
    n = h["nsig"] * h["n_samples"]
    if len(dat) < 2 * n:
        raise ValueError("dat file shorter than header says")
    arr = np.frombuffer(dat, dtype="<i2", count=n).reshape(h["n_samples"], h["nsig"])
    return h["fs"], arr[:, channel].astype(np.float64)


def read_chapman_lead2(mat_bytes: bytes) -> np.ndarray:
    """Lead II (row index 1) of a 12 x N level-4/5 .mat signal."""
    sig = pick_signal(parse_mat(mat_bytes))
    arr = np.frombuffer(sig.data, dtype="<i2" if sig.mi_type == 3 else None).reshape(sig.dims, order="F")
    if arr.shape[0] == 12:
        return arr[1, :].astype(np.float64)
    if arr.shape[1] == 12:
        return arr[:, 1].astype(np.float64)
    raise MatFormatError(f"unexpected signal shape {arr.shape}")


# ---------------------------------------------------------------- sampling

def sample_ids(ids: list[str], n: int, rng: np.random.Generator) -> list[str]:
    ids = sorted(ids)
    if len(ids) <= n:
        return ids
    return sorted(rng.choice(ids, size=n, replace=False).tolist())


def chapman_groups(manifest: pd.DataFrame, dup_ids: set[str]) -> dict[str, list[str]]:
    m = manifest[~manifest["record_id"].astype(str).isin(dup_ids)].copy()
    m["record_id"] = m["record_id"].astype(str)
    excl = m["excluded_other"].astype(str).str.lower().isin(["1", "true"])
    flutter = m["dx_codes"].fillna("").astype(str).apply(lambda s: FLUTTER_CODE in s.split(";"))
    none = m["label_class"] == "none"
    groups = {c: m.loc[(m["label_class"] == c) & ~excl, "record_id"].tolist() for c in CLASSES}
    groups[GROUP_FLUTTER] = m.loc[none & flutter, "record_id"].tolist()
    groups[GROUP_NONE_OTHER] = m.loc[none & ~flutter, "record_id"].tolist()
    return groups


def ptbxl_groups(manifest: pd.DataFrame) -> dict[str, list[str]]:
    m = manifest.copy()
    excl = m["excluded_other"].astype(str).str.lower().isin(["1", "true"])
    return {c: m.loc[(m["label_class"] == c) & ~excl, "ecg_id"].astype(int).astype(str).tolist() for c in CLASSES}


def _failed(dataset: str, rid: str, cls: str) -> dict[str, Any]:
    return {"dataset": dataset, "record_id": rid, "label_class": cls, "hr_bpm": float("nan"),
            "n_peaks": 0, "rr_cv": float("nan"), "quality_ok": False}


def run_chapman(zip_path: str, groups: dict[str, list[str]], n: int, limit: int | None,
                rng: np.random.Generator) -> tuple[list[dict], dict]:
    rows, info = [], {"missing_in_zip": 0, "read_errors": 0}
    with zipfile.ZipFile(zip_path) as zf:
        index = {stem(m): m for m in iter_members(zf, ".mat")}
        for cls, ids in groups.items():
            take = sample_ids(ids, min(n, limit) if limit else n, rng)
            for rid in take:
                member = index.get(rid)
                if member is None:
                    info["missing_in_zip"] += 1
                    continue
                try:
                    x = read_chapman_lead2(zf.read(member))
                    rows.append({"dataset": "chapman", "record_id": rid, "label_class": cls, **heart_rate(x, 500.0)})
                except Exception:
                    info["read_errors"] += 1
                    rows.append(_failed("chapman", rid, cls))
    return rows, info


def run_ptbxl(zip_path: str, groups: dict[str, list[str]], n: int, limit: int | None,
              rng: np.random.Generator) -> tuple[list[dict], dict]:
    rows, info = [], {"missing_in_zip": 0, "read_errors": 0}
    with zipfile.ZipFile(zip_path) as zf:
        index = {m.rsplit("/", 1)[-1]: m for m in zf.namelist()
                 if "records100/" in m and (m.endswith("_lr.dat") or m.endswith("_lr.hea"))}
        for cls, ids in groups.items():
            take = sample_ids(ids, min(n, limit) if limit else n, rng)
            for rid in take:
                base = f"{int(rid):05d}_lr"
                hea, dat = index.get(base + ".hea"), index.get(base + ".dat")
                if hea is None or dat is None:
                    info["missing_in_zip"] += 1
                    continue
                try:
                    fs, x = read_wfdb16(zf.read(hea).decode("latin-1"), zf.read(dat), channel=1)
                    rows.append({"dataset": "ptbxl", "record_id": rid, "label_class": cls, **heart_rate(x, fs)})
                except Exception:
                    info["read_errors"] += 1
                    rows.append(_failed("ptbxl", rid, cls))
    return rows, info


# ---------------------------------------------------------------- summary

def summarise(rows: list[dict]) -> dict[str, dict[str, dict]]:
    df = pd.DataFrame(rows, columns=CSV_COLUMNS)
    out: dict[str, dict[str, dict]] = {}
    for (ds, cls), g in df.groupby(["dataset", "label_class"], sort=True):
        ok = g[g["quality_ok"].astype(bool)]
        hr = ok["hr_bpm"].astype(float)
        k = len(hr)
        entry: dict[str, Any] = {"n": int(len(g)), "n_quality_ok": int(k)}
        if k:
            entry.update({"median_hr": float(hr.median()),
                          "iqr_hr": [float(hr.quantile(0.25)), float(hr.quantile(0.75))],
                          "frac_hr_lt_60": float((hr < 60).mean()),
                          "frac_hr_60_100": float(((hr >= 60) & (hr <= 100)).mean()),
                          "frac_hr_gt_100": float((hr > 100).mean())})
        else:
            entry.update({"median_hr": None, "iqr_hr": None, "frac_hr_lt_60": None,
                          "frac_hr_60_100": None, "frac_hr_gt_100": None})
        out.setdefault(ds, {})[cls] = entry
    return out


def run_check(chapman_zip: str | None, ptbxl_zip: str | None, manifests_dir: str | Path, n: int = 400,
              seed: int = 0, limit: int | None = None, runs_dir: str | Path = runlog.DEFAULT_RUNS_DIR,
              logs_dir: str | Path = runlog.DEFAULT_LOGS_DIR, hash_inputs: bool = True,
              argv: list[str] | None = None) -> tuple[dict, str]:
    md = Path(manifests_dir)
    inputs: list[str | Path] = [p for p in (chapman_zip, ptbxl_zip) if p]
    run = runlog.start_run("p5.hr_check", argv=argv, seed=seed, input_files=inputs, runs_dir=runs_dir,
                           logs_dir=logs_dir, hash_inputs=hash_inputs)
    try:
        rng = np.random.default_rng(seed)
        rows: list[dict] = []
        info: dict[str, Any] = {}
        if chapman_zip:
            man = pd.read_csv(md / "chapman_manifest.csv", dtype=str)
            dups = set(pd.read_csv(md / "chapman_duplicates.csv", dtype=str)["record_id"])
            r, i = run_chapman(chapman_zip, chapman_groups(man, dups), n, limit, rng)
            rows += r
            info["chapman"] = {**i, "n_duplicate_records_excluded": len(dups)}
        if ptbxl_zip:
            man = pd.read_csv(md / "ptbxl_manifest.csv")
            r, i = run_ptbxl(ptbxl_zip, ptbxl_groups(man), n, limit, rng)
            rows += r
            info["ptbxl"] = i
        rec_path, sum_path = md / "hr_check_records.csv", md / "hr_check_summary.json"
        with open(rec_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(CSV_COLUMNS)
            for r in rows:
                w.writerow([r["dataset"], r["record_id"], r["label_class"],
                            "" if r["hr_bpm"] != r["hr_bpm"] else f"{r['hr_bpm']:.2f}", r["n_peaks"],
                            "" if r["rr_cv"] != r["rr_cv"] else f"{r['rr_cv']:.4f}", int(r["quality_ok"])])
        summary = {"run_id": run.run_id, "seed": seed, "n_per_class_max": n, "limit": limit,
                   "method": "crude energy-based R-peak detector, lead II; see p5.hr_check docstring",
                   "quality_rule": f"n_peaks >= {MIN_PEAKS} and rr_cv <= {MAX_RR_CV}",
                   "caveat": "audit only; detector validated on synthetic signals only",
                   "read_info": info, "results": summarise(rows)}
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, sort_keys=True)
            fh.write("\n")
        run.log_step("hr_check", "heart-rate sanity check of rhythm labels (audit only, no records changed)",
                     len(rows), len(rows),
                     "test label/rate consistency with a crude R-peak detector; no relabelling or exclusion",
                     extra={"outputs": [str(rec_path), str(sum_path)], "n": n, "seed": seed})
        run.finish("ok", outputs=[rec_path, sum_path])
        return summary, run.run_id
    except Exception as exc:
        run.finish("failed", error=repr(exc))
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--chapman-zip", default=None)
    ap.add_argument("--ptbxl-zip", default=None)
    ap.add_argument("--manifests-dir", default=str(runlog.REPO_ROOT / "manifests"))
    ap.add_argument("--n", type=int, default=400, help="max records per dataset x class")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=None, help="cap per class (smoke test)")
    ap.add_argument("--runs-dir", default=str(runlog.DEFAULT_RUNS_DIR))
    ap.add_argument("--logs-dir", default=str(runlog.DEFAULT_LOGS_DIR))
    ap.add_argument("--no-input-hash", action="store_true", help="skip SHA-256 of input zips (smoke tests only)")
    args = ap.parse_args(argv)
    if not (args.chapman_zip or args.ptbxl_zip):
        ap.error("give --chapman-zip and/or --ptbxl-zip")
    summary, run_id = run_check(args.chapman_zip, args.ptbxl_zip, args.manifests_dir, args.n, args.seed,
                                args.limit, args.runs_dir, args.logs_dir, not args.no_input_hash,
                                sys.argv if argv is None else argv)
    print(f"run {run_id}")
    for ds, cl in summary["results"].items():
        for c, e in cl.items():
            print(f"{ds:8s} {c:16s} n={e['n']:4d} ok={e['n_quality_ok']:4d} median_hr={e['median_hr']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
