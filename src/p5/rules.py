"""Selective-prediction rules fitted on PTB-XL fold 9 (pre-registration v1.0 section 7).

(a) source percentile: threshold = numpy.quantile(all fold-9 scores, 0.10, method="linear").
(b) empirical target-risk and (c) Clopper-Pearson upper-bound rule, fitted on a
one-record-per-patient subsample of fold 9 (rng = default_rng(4000); patients
sorted by id; one record per patient by rng.integers), walking the grid
0.99 -> 0.40 and keeping the last value before the first failure.

Outcomes for (b) and (c):
  "attainability_failure": fewer than 100 accepted at the strictest grid value,
      or the strictest grid value already fails -> accepts nothing.
  "not_binding": every grid value passes -> threshold 0.40.
  "binding": the stopping rule gives the threshold.

Alpha ladder (keyed to rule (c), applied once on the frozen fit): alpha = 5%
(Y = 2.0 points); if (c) is not binding, alpha = 2% (Y = 0.8); if still not
binding, or attainability fails at any rung, H2 is "not estimable". A failed
attainability is never rescued by another alpha.

    PYTHONPATH=src python3 -m p5.rules --scores runs/<ensemble A run>/predictions/fold9_scores.csv
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta

from . import runlog
from .config import PipelineConfig, load_config, threshold_grid

ATTAIN_FAIL, NOT_BINDING, BINDING = "attainability_failure", "not_binding", "binding"


def cp_upper(k: int, n: int, conf: float) -> float:
    """One-sided Clopper-Pearson upper bound at level ``conf`` for k errors in n."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta.ppf(conf, k + 1, n - k))


@dataclass(frozen=True)
class GridFit:
    threshold: float | None  # None = accepts nothing
    outcome: str
    n_accepted: int
    k_errors: int


def fit_grid_rule(scores: np.ndarray, correct: np.ndarray, grid: list[float], alpha: float, kind: str,
                  min_accept: int, conf: float) -> GridFit:
    if kind not in ("b", "c"):
        raise ValueError("kind is 'b' or 'c'")
    chosen: tuple[float, int, int] | None = None
    for i, tau in enumerate(grid):
        acc = scores >= tau
        n = int(acc.sum())
        k = int((~correct[acc]).sum())
        if i == 0 and n < min_accept:
            return GridFit(None, ATTAIN_FAIL, n, k)
        stat = (k / n) if kind == "b" else cp_upper(k, n, conf)
        if stat > alpha:
            if chosen is None:
                return GridFit(None, ATTAIN_FAIL, n, k)
            return GridFit(chosen[0], BINDING, chosen[1], chosen[2])
        chosen = (tau, n, k)
    return GridFit(chosen[0], NOT_BINDING, chosen[1], chosen[2])


def patient_subsample(record_ids: np.ndarray, patient_ids: np.ndarray, seed: int) -> np.ndarray:
    """Indices of one record per patient (patients and their records sorted by id; numeric when all digits)."""
    def key(v: str):
        return (0, int(v), "") if str(v).isdigit() else (1, 0, str(v))
    rng = np.random.default_rng(seed)
    by_patient: dict[str, list[int]] = {}
    for i, p in enumerate(patient_ids):
        by_patient.setdefault(str(p), []).append(i)
    out = []
    for p in sorted(by_patient, key=key):
        idx = sorted(by_patient[p], key=lambda j: key(str(record_ids[j])))
        out.append(idx[int(rng.integers(len(idx)))])
    return np.asarray(out, dtype=int)


def coverage_risk(scores: np.ndarray, correct: np.ndarray, threshold: float | None) -> dict:
    if threshold is None:
        return {"coverage": 0.0, "selective_risk": None, "n_accepted": 0}
    acc = scores >= threshold
    n = int(acc.sum())
    return {"coverage": n / len(scores), "selective_risk": (float((~correct[acc]).sum()) / n) if n else None,
            "n_accepted": n}


def fit_all(scores: np.ndarray, correct: np.ndarray, record_ids: np.ndarray, patient_ids: np.ndarray,
            cfg: PipelineConfig) -> dict:
    r = cfg["rules"]
    grid = threshold_grid(cfg)
    tau_a = float(np.quantile(scores, r["rule_a"]["quantile"], method=r["rule_a"]["numpy_method"]))
    sub = patient_subsample(record_ids, patient_ids, int(r["rule_b_c_subsample"]["seed"]))
    ss, cs = scores[sub], correct[sub]
    conf, m = float(r["rule_c"]["one_sided_upper_confidence"]), int(r["min_accept"])
    ladder_log, chosen = [], None
    for rung in r["alpha_ladder"]:
        a = float(rung["alpha"])
        fc = fit_grid_rule(ss, cs, grid, a, "c", m, conf)
        ladder_log.append({"alpha": a, "rule_c": asdict(fc)})
        if fc.outcome == ATTAIN_FAIL:
            chosen = None
            break
        if fc.outcome == BINDING:
            chosen = rung
            break
        # not binding: try the next rung
    h2 = "estimable" if chosen is not None else "not_estimable"
    alpha = float(chosen["alpha"]) if chosen else float(r["alpha_ladder"][len(ladder_log) - 1]["alpha"])
    fc = fit_grid_rule(ss, cs, grid, alpha, "c", m, conf)
    fb = fit_grid_rule(ss, cs, grid, alpha, "b", m, conf)
    sub_ids = ",".join(str(x) for x in record_ids[sub])
    res = {
        "alpha": alpha,
        "Y_points": float(chosen["Y_points"]) if chosen else None,
        "h2_status": h2,
        "ladder": ladder_log,
        "rule_a": {"threshold": tau_a, **coverage_risk(scores, correct, tau_a)},
        "rule_b": {**asdict(fb), "fold9_subsample": coverage_risk(ss, cs, fb.threshold),
                   "fold9_all": coverage_risk(scores, correct, fb.threshold)},
        "rule_c": {**asdict(fc), "fold9_subsample": coverage_risk(ss, cs, fc.threshold),
                   "fold9_all": coverage_risk(scores, correct, fc.threshold)},
        "fold9_n_records": int(len(scores)),
        "subsample_n": int(len(sub)),
        "subsample_record_ids_sha256": hashlib.sha256(sub_ids.encode()).hexdigest(),
        "no_abstention_error_fold9": float(np.mean(~correct)),
    }
    if fb.outcome == NOT_BINDING and fc.outcome == BINDING:
        res["rule_b"]["note"] = "not binding while (c) is binding: stays at 0.40, reported descriptively"
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--config")
    ap.add_argument("--smoke", action="store_true", help="allow scores from a smoke-test ensemble run")
    ap.add_argument("--runs-dir", default=None)
    ap.add_argument("--logs-dir", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    up = Path(a.scores).resolve().parents[1]
    if (up / "run.json").exists():
        rec = json.loads((up / "run.json").read_text())
        if rec.get("status") != "ok" or rec.get("config_sha256") != cfg.file_sha256 or (rec.get("smoke") and not a.smoke):
            raise SystemExit(f"scores come from run {up.name} that is not ok, used another config, or is a smoke test")
    elif not a.smoke:
        raise SystemExit("scores must come from a logged ensemble run")
    df = pd.read_csv(a.scores, dtype={"record_id": str, "patient_id": str}, float_precision="round_trip")
    kw = {k: v for k, v in (("runs_dir", a.runs_dir), ("logs_dir", a.logs_dir)) if v}
    run = runlog.start_run("p5.rules", argv=sys.argv if argv is None else argv, input_files=[a.scores, cfg.path],
                           seed=int(cfg["rules"]["rule_b_c_subsample"]["seed"]), **kw)
    try:
        res = fit_all(df["score"].to_numpy(float), df["correct"].to_numpy(int).astype(bool),
                      df["record_id"].to_numpy(), df["patient_id"].to_numpy(), cfg)
        res["config_sha256"] = cfg.file_sha256
        f = run.dir / "rules_fold9.json"
        f.write_text(json.dumps(res, indent=2))
        run.record["summary"] = {k: res[k] for k in ("alpha", "Y_points", "h2_status")}
        run.finish("ok", outputs=[f])
        print(json.dumps(res, indent=1))
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
