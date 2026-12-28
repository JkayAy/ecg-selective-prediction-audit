"""Held-out inference and the confirmatory analysis (pre-registration v1.0 sections 2 and 8).

Two parts:

* ``infer`` — ensemble scores on a held-out split (fold 10 or Chapman). The split
  is loaded through ``splits.load_split``, so it fails unless Lock 1 (and Lock 2
  for Chapman) exist and verify. Writes ``<split>_scores.csv`` in a new run.

* ``analyse`` — H1 and H2 with the bootstrap of section 8 and the ordered
  decision tree of section 2. Inputs are score files only (fold 9 from the
  ensemble run, fold 10 and Chapman from ``infer``); alpha and Y come from the
  frozen fit (``rules_fold9.json``) and are never re-derived.

Bootstrap (B = 2,000; one stream per replicate from SeedSequence(2000).spawn(2000)),
draws in this order per replicate:
  1. fold-9 patients with replacement; rule (a) uses all records of the drawn
     patients; rules (b), (c) use one record per drawn patient (rng.integers over
     that patient's records, records sorted by numeric id);
  2. fold-10 patients with replacement (all their records);
  3. Chapman records with replacement;
  4. refit (a), (b), (c) on the resampled fold 9 with alpha fixed;
  5. delta_cov(a) = cov_Chapman - cov_fold10; V(c) = risk_Chapman(c) - alpha;
     V10(c) = risk_fold10(c) - alpha.
A replicate where (c) accepts nothing or is not binding has undefined V and is
excluded from the H2 interval; if more than 2.5% are excluded H2 is not estimable.

Confirmatory interval: percentile interval [lo, hi] with median m, widened to
[m - sqrt(2)(m - lo), m + sqrt(2)(hi - m)] while ``widen`` is true (Chapman
repeat-recording CHECK open). The plain interval is always reported too. The gate
uses the plain V10(c) interval.

    PYTHONPATH=src python3 -m p5.confirm infer --ensemble-run runs/<A> --split ptbxl_test
    PYTHONPATH=src python3 -m p5.confirm analyse --ensemble-run runs/<A> --rules-run runs/<rules A> \
        --fold10 runs/<inf>/ptbxl_test_scores.csv --chapman runs/<inf>/chapman_scores.csv
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import runlog
from .config import PipelineConfig, load_config, threshold_grid
from .rules import BINDING, NOT_BINDING, fit_grid_rule

SQRT2 = math.sqrt(2.0)


# ------------------------------------------------------------------ held-out inference

def infer(ens_run: Path, split_name: str, cfg: PipelineConfig, device: str, array_dir: str | None = None,
          logits_out: Path | None = None) -> pd.DataFrame:
    import torch

    from .splits import ARRAY_DIR, load_split
    from .train import ensemble_proba, load_model, predict_logits

    summ = json.loads((ens_run / "ensemble_summary.json").read_text())
    s = load_split(split_name, array_dir or ARRAY_DIR)  # raises LockError before the lock
    logits = []
    for mem in summ["members"]:
        ck = torch.load(ens_run / mem["checkpoint"], map_location="cpu", weights_only=False)
        logits.append(predict_logits(load_model(cfg, ck["hp"], ck["state"], device), s.x, device))
    p = ensemble_proba(logits, float(summ["temperature"]))
    if logits_out is not None:
        np.savez(logits_out, logits=np.stack(logits), record_id=s.record_id, y=s.y)
    pred = p.argmax(axis=1)
    df = pd.DataFrame({"record_id": s.record_id, "patient_id": s.patient_id, "y": s.y, "pred": pred,
                       "score": p.max(axis=1), "correct": (pred == s.y).astype(int)})
    for j, c in enumerate(cfg["data"]["classes"]):  # full probabilities: S3 merges them
        df[f"p_{c}"] = p[:, j]
    if s.extra:  # chapman_other: carry its labels and Dx codes
        for k, v in s.extra.items():
            df[k] = v
    return df


# ------------------------------------------------------------------ helpers

def _key(v: str):
    v = str(v)
    return (0, int(v), "") if v.isdigit() else (1, 0, v)


def patient_groups(record_ids: np.ndarray, patient_ids: np.ndarray) -> tuple[list[str], list[np.ndarray]]:
    groups: dict[str, list[int]] = {}
    for i, p in enumerate(patient_ids):
        groups.setdefault(str(p), []).append(i)
    pats = sorted(groups, key=_key)
    return pats, [np.asarray(sorted(groups[p], key=lambda j: _key(record_ids[j])), dtype=int) for p in pats]


def cov_risk(scores: np.ndarray, correct: np.ndarray, tau: float | None) -> tuple[float, float]:
    if tau is None:
        return 0.0, float("nan")
    acc = scores >= tau
    n = int(acc.sum())
    return n / len(scores), (float((~correct[acc]).sum()) / n if n else float("nan"))


def fit_three(s9: np.ndarray, c9: np.ndarray, s9_sub: np.ndarray, c9_sub: np.ndarray, alpha: float,
              cfg: PipelineConfig) -> dict:
    r = cfg["rules"]
    grid = threshold_grid(cfg)
    m, conf = int(r["min_accept"]), float(r["rule_c"]["one_sided_upper_confidence"])
    fb = fit_grid_rule(s9_sub, c9_sub, grid, alpha, "b", m, conf)
    fc = fit_grid_rule(s9_sub, c9_sub, grid, alpha, "c", m, conf)
    return {"a": float(np.quantile(s9, r["rule_a"]["quantile"], method=r["rule_a"]["numpy_method"])),
            "b": fb.threshold, "c": fc.threshold, "b_outcome": fb.outcome, "c_outcome": fc.outcome}


def interval(vals: np.ndarray, widen: bool) -> dict:
    lo, m, hi = (float(np.percentile(vals, q)) for q in (2.5, 50.0, 97.5))
    plain = {"lo": lo, "median": m, "hi": hi}
    if not widen:
        return {"plain": plain, "confirmatory": plain, "widened": False}
    return {"plain": plain, "confirmatory": {"lo": m - SQRT2 * (m - lo), "median": m, "hi": m + SQRT2 * (hi - m)},
            "widened": True}


def h1_outcome(ci: dict, x: float) -> str:
    if ci["hi"] < -x:
        return "supported: coverage fell by more than 5 points"
    if ci["lo"] > -x:
        return "contradicted: coverage fell by less than 5 points (the data are compatible with a smaller drop)"
    return "inconclusive: the data do not settle whether the drop exceeds 5 points"


def h2_outcome(ci: dict, y: float, ypts: float) -> str:
    if ci["lo"] > y:
        return f"supported: risk exceeded the target by more than {ypts:g} points"
    if ci["hi"] < y:
        return f"contradicted: risk exceeded the target by less than {ypts:g} points"
    return "inconclusive"


# ------------------------------------------------------------------ analysis

def analyse(f9: pd.DataFrame, f10: pd.DataFrame, ext: pd.DataFrame, frozen: dict, cfg: PipelineConfig,
            widen: bool, n_boot: int | None = None) -> dict:
    alpha = float(frozen["alpha"])
    x = 0.05  # H1 margin X = 5 points (prereg section 2)
    s9, c9 = f9["score"].to_numpy(float), f9["correct"].to_numpy(int).astype(bool)
    s10, c10 = f10["score"].to_numpy(float), f10["correct"].to_numpy(int).astype(bool)
    se, ce = ext["score"].to_numpy(float), ext["correct"].to_numpy(int).astype(bool)
    taus = {"a": frozen["rule_a"]["threshold"], "b": frozen["rule_b"]["threshold"], "c": frozen["rule_c"]["threshold"]}

    point = {}
    for k, t in taus.items():
        cov10, r10 = cov_risk(s10, c10, t)
        cove, re = cov_risk(se, ce, t)
        point[k] = {"threshold": t, "fold10_coverage": cov10, "fold10_risk": r10, "ext_coverage": cove,
                    "ext_risk": re, "delta_cov": cove - cov10, "delta_risk": re - r10}
    for k in ("b", "c"):
        point[k]["V10"] = point[k]["fold10_risk"] - alpha
        point[k]["V_ext"] = point[k]["ext_risk"] - alpha

    res: dict = {"alpha": alpha, "Y_points": frozen["Y_points"], "X_points": 5.0, "point_frozen": point,
                 "h2_status_frozen_fit": frozen["h2_status"], "widened": widen}

    # Step 1, estimability on the frozen fit
    if frozen["h2_status"] != "estimable" or taus["c"] is None:
        res["H2"] = {"outcome": "not estimable", "reason": "frozen fit: " + str(frozen["h2_status"])}
    if taus["a"] is None:
        res["H1"] = {"outcome": "not estimable"}

    b = int(n_boot if n_boot is not None else cfg["bootstrap"]["B"])
    streams = np.random.SeedSequence(int(cfg["bootstrap"]["seed_sequence"])).spawn(b)
    rf_rid, rf_pid = f9["record_id"].astype(str).to_numpy(), f9["patient_id"].astype(str).to_numpy()
    _, g9 = patient_groups(rf_rid, rf_pid)
    _, g10 = patient_groups(f10["record_id"].astype(str).to_numpy(), f10["patient_id"].astype(str).to_numpy())
    dcov_a, v_c, v10_c, excl = [], [], [], 0
    # Deviation D1 (decided 24 Nov 2026 before any held-out inference; prereg/deviations_log.md):
    # a replicate where rule (c) is not binding keeps the procedure's own output, threshold 0.40
    # (last grid value), instead of being excluded. Attainability failures are still excluded.
    d1_v, d1_v10, d1_excl = [], [], 0
    loosest = threshold_grid(cfg)[-1]
    c1 = {"V_b": [], "cov_b": [], "cov_c": [], "Vb_minus_Vc": [], "covb_minus_covc": [], "cov_a_ext": [], "risk_a_ext": []}
    for ss in streams:
        rng = np.random.default_rng(ss)
        # 1. fold-9 patients
        pick9 = rng.integers(0, len(g9), len(g9))
        all9 = np.concatenate([g9[i] for i in pick9])
        sub9 = np.array([g9[i][int(rng.integers(len(g9[i])))] for i in pick9], dtype=int)
        # 2. fold-10 patients
        pick10 = rng.integers(0, len(g10), len(g10))
        all10 = np.concatenate([g10[i] for i in pick10])
        # 3. Chapman records
        ie = rng.integers(0, len(se), len(se))
        # 4. refit with alpha fixed
        t = fit_three(s9[all9], c9[all9], s9[sub9], c9[sub9], alpha, cfg)
        # 5. statistics
        ca10, _ = cov_risk(s10[all10], c10[all10], t["a"])
        cae, rae = cov_risk(se[ie], ce[ie], t["a"])
        dcov_a.append(cae - ca10)
        c1["cov_a_ext"].append(cae)
        c1["risk_a_ext"].append(rae)
        tc_d1 = t["c"] if t["c_outcome"] == BINDING else (loosest if t["c_outcome"] == NOT_BINDING else None)
        if tc_d1 is None:
            d1_excl += 1
        else:
            _, r10d = cov_risk(s10[all10], c10[all10], tc_d1)
            _, red = cov_risk(se[ie], ce[ie], tc_d1)
            if math.isnan(r10d) or math.isnan(red):
                d1_excl += 1
            else:
                d1_v.append(red - alpha)
                d1_v10.append(r10d - alpha)
        if t["c_outcome"] != BINDING:
            excl += 1
            continue
        _, rc10 = cov_risk(s10[all10], c10[all10], t["c"])
        _, rce = cov_risk(se[ie], ce[ie], t["c"])
        if math.isnan(rc10) or math.isnan(rce):
            excl += 1
            continue
        v_c.append(rce - alpha)
        v10_c.append(rc10 - alpha)
        # C1 (descriptive): rule (b) next to rule (c), only where both are defined
        if t["b"] is not None:
            cbe, rbe = cov_risk(se[ie], ce[ie], t["b"])
            cce, _ = cov_risk(se[ie], ce[ie], t["c"])
            if not math.isnan(rbe):
                c1["V_b"].append(rbe - alpha)
                c1["cov_b"].append(cbe)
                c1["cov_c"].append(cce)
                c1["Vb_minus_Vc"].append((rbe - alpha) - (rce - alpha))
                c1["covb_minus_covc"].append(cbe - cce)

    # C1 and rule (a) descriptives: plain percentile intervals, exploratory
    res["C1_descriptive"] = {k: ({"n": len(v), **interval(np.asarray(v), False)["plain"]} if len(v) else None)
                             for k, v in c1.items()}
    res["C1_note"] = "descriptive only; rules are points on one risk-coverage curve, never ranked on risk alone"

    # H1
    if "H1" not in res:
        ci = interval(np.asarray(dcov_a), widen)
        res["H1"] = {"statistic": "delta_cov(a)", "point": point["a"]["delta_cov"], **ci,
                     "outcome": h1_outcome(ci["confirmatory"], x), "B": b}

    # H2
    if "H2" not in res:
        share = excl / b
        res["H2_excluded_share"] = share
        if share > float(cfg["bootstrap"]["max_excluded_share"]):
            res["H2"] = {"outcome": "not estimable", "reason": f"{share:.1%} of replicates excluded"}
        else:
            v_c_a, v10_a = np.asarray(v_c), np.asarray(v10_c)
            gate_ci = interval(v10_a, widen=False)["plain"]
            gate = gate_ci["lo"] > 0
            stat = v_c_a - v10_a if gate else v_c_a
            ci = interval(stat, widen)
            y = float(frozen["Y_points"]) / 100.0
            res["H2"] = {"statistic": "V(c) minus V10(c) (transfer-specific)" if gate else "V(c)",
                         "gate_fired": gate, "V10_plain_interval": gate_ci,
                         "point": point["c"]["V_ext"] - (point["c"]["V10"] if gate else 0.0), **ci,
                         "outcome": h2_outcome(ci["confirmatory"], y, float(frozen["Y_points"])),
                         "B_used": int(len(v_c_a))}
    # Deviation D1, reported after the registered H2 and labelled as a deviation
    if frozen["h2_status"] == "estimable" and taus["c"] is not None:
        share = d1_excl / b
        d1: dict = {"label": "DEVIATION D1 (decided before held-out inference): not-binding replicates use "
                             "threshold 0.40 instead of being excluded; secondary to the registered H2",
                    "excluded_share": share}
        if share > float(cfg["bootstrap"]["max_excluded_share"]):
            d1["outcome"] = "not estimable"
        else:
            v, v10 = np.asarray(d1_v), np.asarray(d1_v10)
            gate_ci = interval(v10, widen=False)["plain"]
            gate = gate_ci["lo"] > 0
            stat = v - v10 if gate else v
            ci = interval(stat, widen)
            y = float(frozen["Y_points"]) / 100.0
            d1.update({"statistic": "V(c) minus V10(c) (transfer-specific)" if gate else "V(c)", "gate_fired": gate,
                       "V10_plain_interval": gate_ci,
                       "point": point["c"]["V_ext"] - (point["c"]["V10"] if gate else 0.0), **ci,
                       "outcome": h2_outcome(ci["confirmatory"], y, float(frozen["Y_points"])),
                       "B_used": int(len(v))})
        res["H2_deviation_D1"] = d1
    return res


# ------------------------------------------------------------------ CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("infer")
    pi.add_argument("--ensemble-run", required=True)
    pi.add_argument("--split", required=True, choices=["ptbxl_test", "chapman", "chapman_other"])
    pi.add_argument("--device", default="cuda")
    pa = sub.add_parser("analyse")
    pa.add_argument("--ensemble-run", required=True)
    pa.add_argument("--rules-run", required=True)
    pa.add_argument("--fold10", required=True)
    pa.add_argument("--chapman", required=True)
    pa.add_argument("--no-widen", action="store_true", help="only after the repeat-recording CHECK is closed (logged)")
    pa.add_argument("--n-boot", type=int, default=None, help="tests only; the confirmatory run uses B from the config")
    for p in (pi, pa):
        p.add_argument("--config")
        p.add_argument("--runs-dir", default=None)
        p.add_argument("--logs-dir", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    kw = {k: v for k, v in (("runs_dir", a.runs_dir), ("logs_dir", a.logs_dir)) if v}
    ens = Path(a.ensemble_run)
    inputs = [cfg.path, ens / "ensemble_summary.json"]
    if a.cmd == "analyse":
        inputs += [Path(a.rules_run) / "rules_fold9.json", ens / "predictions" / "fold9_scores.csv",
                   Path(a.fold10), Path(a.chapman)]
    run = runlog.start_run(f"p5.confirm.{a.cmd}", argv=sys.argv if argv is None else argv, input_files=inputs,
                           seed=int(cfg["bootstrap"]["seed_sequence"]) if a.cmd == "analyse" else None, **kw)
    run.record["config_sha256"] = cfg.file_sha256
    try:
        if a.cmd == "infer":
            lg = run.dir / f"{a.split}_member_logits.npz"
            df = infer(ens, a.split, cfg, a.device, logits_out=lg)
            f = run.dir / f"{a.split}_scores.csv"
            df.to_csv(f, index=False, float_format="%.17g")
            run.record["summary"] = {"split": a.split, "n": int(len(df)), "error_rate": float(1 - df["correct"].mean())}
            run.finish("ok", outputs=[f, lg])
        else:
            rd = lambda p: pd.read_csv(p, dtype={"record_id": str, "patient_id": str}, float_precision="round_trip")  # noqa: E731
            frozen = json.loads((Path(a.rules_run) / "rules_fold9.json").read_text())
            if frozen.get("config_sha256") != cfg.file_sha256:
                raise SystemExit("rules run used a different config")
            res = analyse(rd(ens / "predictions" / "fold9_scores.csv"), rd(a.fold10), rd(a.chapman), frozen, cfg,
                          widen=not a.no_widen, n_boot=a.n_boot)
            f = run.dir / "confirmatory.json"
            f.write_text(json.dumps(res, indent=2))
            run.record["summary"] = {"H1": res["H1"]["outcome"], "H2": res["H2"]["outcome"],
                                     "H2_deviation_D1": res.get("H2_deviation_D1", {}).get("outcome")}
            run.finish("ok", outputs=[f])
            print(json.dumps({"H1": res["H1"], "H2": res["H2"], "H2_deviation_D1": res.get("H2_deviation_D1")}, indent=1))
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
