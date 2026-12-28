"""Size and power of the pre-registered H1 and H2 decisions (SYNTHETIC DATA ONLY).

Scenarios are calibrated on very large synthetic samples so the TRUE effect sits at
a chosen value (H1 edge: delta_cov(a) = -5 pp; H2 edge: V(c) = +2 pp; plus larger
effects).  For each scenario many synthetic datasets of the real sizes are drawn,
the full pipeline (rule refit inside a bootstrap) is run, and the share of datasets
in which H1 (upper 97.5% bound < -5 pp) or H2 (lower 2.5% bound > +2 pp; gate: if the lower 2.5% limit of V10(c) is above 0, V(c) - V10(c) is used instead) is
declared supported is reported.  Rejection probability at the edge approximates
the test size; elsewhere it is power.  Fixed ensemble, independent records, no
clustering or training variance: results are optimistic.

Usage: PYTHONPATH=src python3 -m p5.ci_power [--datasets 300 --reps 200]
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
from . import runlog
from .ci_simulation import ALPHA, GRID, cov_risk, draw, fit_rules, correct

A_, B_ = 0.4, 4.0
N9, N10, NT = 2045, 2047, 34326


def pop_effects(shift_s, shift_c, rng, n=400_000):
    s9 = draw(rng, n, A_, B_); c9 = correct(rng, s9)
    s10 = draw(rng, n, A_, B_); c10 = correct(rng, s10)
    st = np.clip(draw(rng, n, A_, B_) - shift_s, 0.2, 1.0); ct = correct(rng, st, shift_c)
    t = fit_rules(s9, c9)
    cov10, _ = cov_risk(s10, c10, t["a"]); covt, _ = cov_risk(st, ct, t["a"])
    out = {"dcov_a": covt - cov10}
    if t["c"] is not None:
        _, rk = cov_risk(st, ct, t["c"]); out["V_c"] = rk - ALPHA
    return out


def bisect(f, lo, hi, target, it=22):
    for _ in range(it):
        mid = (lo + hi) / 2
        if (f(mid) - target) * (f(lo) - target) <= 0: hi = mid
        else: lo = mid
    return (lo + hi) / 2


def calibrate(rng):
    sc = {}
    for name, tgt in (("H1_edge", -0.05), ("H1_at_-8", -0.08)):
        ss = bisect(lambda x: pop_effects(x, 0.0, np.random.default_rng(1))["dcov_a"], 0.0, 0.4, tgt)
        sc[name] = (ss, 0.0)
    for name, tgt in (("H2_edge", 0.02), ("H2_at_+4", 0.04), ("H2_at_+6", 0.06)):
        sc_ = bisect(lambda x: pop_effects(0.0, x, np.random.default_rng(1))["V_c"], 0.0, 0.3, tgt)
        sc[name] = (0.0, sc_)
    return sc


def decide(rng, ss, sc, reps):
    s9, s10 = draw(rng, N9, A_, B_), draw(rng, N10, A_, B_)
    c9, c10 = correct(rng, s9), correct(rng, s10)
    st = np.clip(draw(rng, NT, A_, B_) - ss, 0.2, 1.0); ct = correct(rng, st, sc)
    d, v, v10, vx = [], [], [], []
    for _ in range(reps):
        i9, i10, it = rng.integers(0, N9, N9), rng.integers(0, N10, N10), rng.integers(0, NT, NT)
        t = fit_rules(s9[i9], c9[i9])
        cov10, _ = cov_risk(s10[i10], c10[i10], t["a"]); covt, _ = cov_risk(st[it], ct[it], t["a"])
        d.append(covt - cov10)
        if t["c"] is not None:
            _, rk = cov_risk(st[it], ct[it], t["c"]); _, rk10 = cov_risk(s10[i10], c10[i10], t["c"])
            v.append(rk - ALPHA); v10.append(rk10 - ALPHA); vx.append(rk - rk10)
    h1 = np.percentile(d, 97.5) < -0.05
    ok = len(v) >= 0.975 * reps
    gate = ok and np.percentile(v10, 2.5) > 0.0  # clear in-distribution miss: lower 2.5% limit of V10 above 0
    h2 = ok and np.percentile(vx if gate else v, 2.5) > 0.02
    return bool(h1), bool(h2), bool(gate)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out-dir", default=str(runlog.REPO_ROOT / "manifests"))
    ap.add_argument("--runs-dir", default=str(runlog.DEFAULT_RUNS_DIR))
    ap.add_argument("--logs-dir", default=str(runlog.DEFAULT_LOGS_DIR))
    ap.add_argument("--datasets", type=int, default=300)
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--only", default="", help="comma-separated scenario names to run")
    a = ap.parse_args(argv)
    run = runlog.start_run("p5.ci_power", argv=sys.argv, seed=a.seed, runs_dir=a.runs_dir, logs_dir=a.logs_dir)
    try:
        sc = calibrate(np.random.default_rng(a.seed))
        res = {"synthetic_data_only": True, "datasets": a.datasets, "reps": a.reps, "scenarios": {}}
        for i, (name, (ss, scc)) in enumerate(sc.items()):
            if a.only and name not in a.only.split(","):
                continue
            rng = np.random.default_rng(a.seed + 100 + i)
            h = np.array([decide(rng, ss, scc, a.reps) for _ in range(a.datasets)])
            res["scenarios"][name] = {"shift_s": round(ss, 4), "shift_c": round(scc, 4),
                                      "P_H1_supported": float(h[:, 0].mean()), "P_H2_supported": float(h[:, 1].mean()),
                                      "P_V10_gate_fired": float(h[:, 2].mean())}
            print(name, res["scenarios"][name], flush=True)
        out = Path(a.out_dir) / "ci_power.json"
        out.write_text(json.dumps(res, indent=2) + "\n")
        run.log_step("ci_power", "synthetic size and power simulation; no real data", None, None,
                     "check that H1/H2 decisions have acceptable size and power at the registered margins")
        run.finish("ok", outputs=[out])
    except Exception as exc:  # noqa: BLE001
        run.finish("failed", error=repr(exc)); raise
    print(f"run {run.run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
