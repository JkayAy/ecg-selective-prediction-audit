"""Interval half-width simulation for the pre-registered tests (SYNTHETIC DATA ONLY).

Purpose: before the freeze, check that the planned sample sizes can support the
margins X (H1) and Y (H2).  No real model output is used.  The synthetic model is
stylised: a confidence score s in (0.2, 1] with most mass near 1 (mean about 0.93); on the source P(correct | s) = s
(perfect calibration); on the target the confidence distribution shifts down by
``shift_s`` and P(correct | s) = s - ``shift_c``.  Both are scenario knobs, not
estimates.  Rules (a), (b), (c) follow the v0.4 pre-registration.

Per scenario: draw one synthetic dataset set (fold 9, fold 10, target), then run a
bootstrap in which every rule is refitted on the resampled fold 9.  Reported:
the point value and the one-sided 97.5% bounds (2.5th and 97.5th percentile) for
delta_cov(a), delta_risk(b), delta_risk(c), V(c) = target risk - alpha.

Usage: PYTHONPATH=src python3 -m p5.ci_simulation [--out-dir manifests]
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
from scipy.stats import beta as beta_dist
from . import runlog

GRID = np.round(np.arange(0.99, 0.395, -0.01), 2)  # 0.99 ... 0.40, strict to loose
ALPHA, CP_LEVEL, MIN_ACCEPT = 0.05, 0.90, 100


def draw(rng, n, a, b):
    s = 1.0 - 0.8 * rng.beta(a, b, n)  # mass near 1, as for a CNN ensemble max-probability
    return s


def correct(rng, s, shift_c=0.0):
    return rng.random(len(s)) < np.clip(s - shift_c, 0, 1)


def cp_upper(k, n, conf=CP_LEVEL):
    return 1.0 if k >= n else float(beta_dist.ppf(conf, k + 1, n - k))


def fit_rules(s9, c9):
    """Return thresholds for rules (a), (b), (c) on fold 9 (None = accepts nothing)."""
    tau_a = float(np.quantile(s9, 0.10))
    out = {"a": tau_a}
    for rule in ("b", "c"):
        chosen = None
        for tau in GRID:
            acc = s9 >= tau
            n = int(acc.sum())
            if n < MIN_ACCEPT:
                break  # grid is strict-to-loose; fewer than 100 accepted at the strictest stops everything
            k = int((~c9[acc]).sum())
            stat = k / n if rule == "b" else cp_upper(k, n)
            if stat > ALPHA:
                break
            chosen = tau
        out[rule] = chosen
    return out


def cov_risk(s, c, tau):
    if tau is None:
        return 0.0, float("nan")
    acc = s >= tau
    n = int(acc.sum())
    return n / len(s), (float((~c[acc]).sum()) / n if n else float("nan"))


def one_scenario(seed, n9, n10, nt, shift_s, shift_c, reps):
    rng = np.random.default_rng(seed)
    a, b = 0.4, 4.0
    s9, s10 = draw(rng, n9, a, b), draw(rng, n10, a, b)
    c9, c10 = correct(rng, s9), correct(rng, s10)
    st = np.clip(draw(rng, nt, a, b) - shift_s, 0.2, 1.0)
    ct = correct(rng, st, shift_c)

    def stats(i9, i10, it):
        t = fit_rules(s9[i9], c9[i9])
        res = {}
        for r in ("a", "b", "c"):
            cov10, risk10 = cov_risk(s10[i10], c10[i10], t[r])
            covt, riskt = cov_risk(st[it], ct[it], t[r])
            res[f"dcov_{r}"] = covt - cov10
            res[f"drisk_{r}"] = riskt - risk10
            res[f"V_{r}"] = riskt - ALPHA
        return res

    point = stats(np.arange(n9), np.arange(n10), np.arange(nt))
    boots = {k: [] for k in point}
    for _ in range(reps):
        r = stats(rng.integers(0, n9, n9), rng.integers(0, n10, n10), rng.integers(0, nt, nt))
        for k, v in r.items():
            boots[k].append(v)
    out = {}
    for k in ("dcov_a", "drisk_b", "drisk_c", "V_c"):
        x = np.array(boots[k], dtype=float)
        x = x[~np.isnan(x)]
        lo, hi = np.percentile(x, [2.5, 97.5])
        out[k] = {"point_pp": round(100 * point[k], 2), "lower_2.5_pp": round(100 * lo, 2),
                  "upper_97.5_pp": round(100 * hi, 2), "halfwidth_pp": round(50 * (hi - lo), 2), "n_valid": len(x)}
    out["thresholds"] = {r: (None if v is None else float(v)) for r, v in fit_rules(s9, c9).items()}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out-dir", default=str(runlog.REPO_ROOT / "manifests"))
    ap.add_argument("--runs-dir", default=str(runlog.DEFAULT_RUNS_DIR))
    ap.add_argument("--logs-dir", default=str(runlog.DEFAULT_LOGS_DIR))
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    run = runlog.start_run("p5.ci_simulation", argv=sys.argv, seed=a.seed, runs_dir=a.runs_dir, logs_dir=a.logs_dir)
    try:
        n9, n10, nt = 2045, 2047, 34326  # real fold sizes and deduplicated Chapman single-class count
        scen = {"mild_shift": (0.03, 0.02), "moderate_shift": (0.06, 0.04), "severe_shift": (0.10, 0.08)}
        result = {"synthetic_data_only": True, "n_fold9": n9, "n_fold10": n10, "n_target": nt, "reps": a.reps,
                  "alpha": ALPHA, "scenarios": {}}
        for i, (name, (ss, sc)) in enumerate(scen.items()):
            result["scenarios"][name] = {"shift_s": ss, "shift_c": sc,
                                         **one_scenario(a.seed + i, n9, n10, nt, ss, sc, a.reps)}
        out = Path(a.out_dir) / "ci_simulation.json"
        out.write_text(json.dumps(result, indent=2) + "\n")
        run.log_step("ci_simulation", "synthetic interval half-width simulation; no real data", None, None,
                     "check that sample sizes support the pre-registered margins")
        run.finish("ok", outputs=[out])
    except Exception as exc:  # noqa: BLE001
        run.finish("failed", error=repr(exc))
        raise
    print(f"run {run.run_id}: wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
