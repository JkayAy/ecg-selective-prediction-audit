"""Secondary and sensitivity analyses (pre-registration v1.0 sections 2 and 10). All exploratory.

Nothing here changes H1 or H2. Every result is labelled exploratory or sensitivity.
Bootstrap intervals are plain percentile intervals; each analysis uses its own
stream family SeedSequence([2000, k]) (k fixed per analysis below) so results do
not depend on the order the analyses run in.

Contents:
  H3   abstention by age band and sex, class-standardised to the fold-10 class mix;
       selective risk among accepted; cells with < 50 records of a class flagged.
  S1   abstention on Chapman records outside the five classes (flutter-coded,
       multi-class, other) vs in-scope records.
  S2   small-label recalibration of rule (b) (n = 100, 250, 500; 200 repeats; seed 3000).
  S3   (i) regular sinus (SR+SB+ST) vs SA vs AFIB; (ii) AFIB vs rest; ensemble-A
       probabilities merged, rules refitted on fold 9 (ladder as registered).
  Sensitivities (section 10): temperature off; alpha 2% and 10%; importance-weighted
       H1/H2 statistics; label-set-correct Chapman analysis with the 927 multi-class
       records; duplicate handling (keep both, keep one); rate-boundary error
       decomposition (SR/SB/ST confusions).

    PYTHONPATH=src python3 -m p5.exploratory --ensemble-run runs/<A> --rules-run runs/<rules A> \\
        --infer-runs runs/<fold10 inf> runs/<chapman inf> runs/<chapman_other inf>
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
from .config import REPO_ROOT, PipelineConfig, load_config, threshold_grid
from .confirm import cov_risk, fit_three, patient_groups
from .rules import BINDING, fit_all, fit_grid_rule
from .train import ensemble_proba, softmax_np

CLASSES = ["SR", "SB", "ST", "SA", "AFIB"]
RATE = {0, 1, 2}  # SR, SB, ST
FLUTTER = "164890007"
AGE_BANDS = [(0, 40, "<40"), (40, 65, "40-64"), (65, 90, "65-89"), (90, 10**6, "90+")]
SNOMED = {"426783006": 0, "426177001": 1, "427084000": 2, "427393009": 3, "164889003": 4}


def _pi(v) -> dict | None:
    v = np.asarray([x for x in v if not (isinstance(x, float) and math.isnan(x))], dtype=float)
    if len(v) == 0:
        return None
    return {"lo": float(np.percentile(v, 2.5)), "median": float(np.median(v)), "hi": float(np.percentile(v, 97.5)),
            "n_rep": int(len(v))}


def _streams(k: int, b: int):
    return np.random.SeedSequence([2000, k]).spawn(b)


def thresholds(frozen: dict) -> dict:
    return {r: frozen[f"rule_{r}"]["threshold"] for r in ("a", "b", "c")}


# ------------------------------------------------------------------ H3

def age_band(age: float) -> str | None:
    if age is None or (isinstance(age, float) and math.isnan(age)):
        return None
    if age == 300:  # PTB-XL top-code for 90 and over
        return "90+"
    if age < 0 or age > 120:
        return None
    for lo, hi, lab in AGE_BANDS:
        if lo <= age < hi:
            return lab
    return None


def h3(df: pd.DataFrame, taus: dict, mix: np.ndarray, b: int, k: int, cluster: np.ndarray | None) -> dict:
    """df needs y, score, correct, age_band, sex. cluster: patient groups for resampling (PTB-XL) or None (records)."""
    out: dict = {}
    for var in ("age_band", "sex"):
        levels = sorted(x for x in df[var].dropna().unique())
        res = {}
        for lev in levels:
            sub = df[df[var] == lev]
            counts = np.bincount(sub["y"], minlength=5)
            res[str(lev)] = {"n": int(len(sub)), "class_counts": counts.tolist(),
                             "unreliable_classes": [CLASSES[j] for j in range(5) if counts[j] < 50]}
        out[var] = {"levels": res, "excluded_missing": int(df[var].isna().sum())}

    def stats(d: pd.DataFrame) -> dict:
        r = {}
        for rule, t in taus.items():
            if t is None:
                continue
            acc = d["score"].to_numpy() >= t
            for var in ("age_band", "sex"):
                for lev, g in d.groupby(var):
                    gi = g.index.to_numpy()
                    a = acc[d.index.get_indexer(gi)]
                    y = g["y"].to_numpy()
                    rates = np.array([(1 - a[y == j].mean()) if (y == j).any() else np.nan for j in range(5)])
                    ok = ~np.isnan(rates)
                    std = float(np.sum(mix[ok] * rates[ok]) / mix[ok].sum()) if ok.any() else np.nan
                    acc_c = g["correct"].to_numpy()[a]
                    r[(rule, var, str(lev), "abstention_std")] = std
                    r[(rule, var, str(lev), "abstention_crude")] = float(1 - a.mean())
                    r[(rule, var, str(lev), "selective_risk")] = float(1 - acc_c.mean()) if len(acc_c) else np.nan
        return r

    d = df.reset_index(drop=True)
    point = stats(d)
    reps: dict = {key: [] for key in point}
    for ss in _streams(k, b):
        rng = np.random.default_rng(ss)
        if cluster is None:
            idx = rng.integers(0, len(d), len(d))
        else:
            pick = rng.integers(0, len(cluster), len(cluster))
            idx = np.concatenate([cluster[i] for i in pick])
        st = stats(d.iloc[idx].reset_index(drop=True))
        for key in reps:
            reps[key].append(st.get(key, np.nan))
    out["estimates"] = [{"rule": key[0], "variable": key[1], "level": key[2], "quantity": key[3],
                         "point": point[key], "ci": _pi(reps[key])} for key in point]
    return out


# ------------------------------------------------------------------ S1

def s1(other: pd.DataFrame, ext: pd.DataFrame, taus: dict) -> dict:
    dx = other["dx_codes"].fillna("").astype(str)
    flutter = dx.apply(lambda s: FLUTTER in s.split(";"))
    groups = {
        "in_scope": ext,
        "flutter_coded_none": other[(other["label_class"] == "none") & flutter & ~other["in_duplicate_pair"]],
        "multi_class": other[(other["label_class"] == "multi") & ~other["in_duplicate_pair"]],
        "other_none": other[(other["label_class"] == "none") & ~flutter & ~other["in_duplicate_pair"]],
    }
    res = {}
    for g, d in groups.items():
        s = d["score"].to_numpy(float)
        res[g] = {"n": int(len(d)), **{f"abstention_{r}": (float((s < t).mean()) if t is not None and len(s) else None)
                                         for r, t in taus.items()}}
    res["wording"] = "records carrying the dataset's atrial-flutter annotation, not independently verified"
    return res


# ------------------------------------------------------------------ S2

def s2(ext: pd.DataFrame, alpha: float, cfg: PipelineConfig) -> dict:
    grid = threshold_grid(cfg)
    conf = float(cfg["rules"]["rule_c"]["one_sided_upper_confidence"])
    s, c = ext["score"].to_numpy(float), ext["correct"].to_numpy(int).astype(bool)
    rng_seq = np.random.SeedSequence(int(cfg["seeds_other"]["S2_repeats"])).spawn(3 * 200)
    out = {}
    for j, n in enumerate((100, 250, 500)):
        rows = []
        for rep in range(200):
            rng = np.random.default_rng(rng_seq[j * 200 + rep])
            idx = rng.permutation(len(s))
            fit, ev = idx[:n], idx[n:]
            f = fit_grid_rule(s[fit], c[fit], grid, alpha, "b", 1, conf)  # no 100-record floor (sensitivity config)
            cov, risk = cov_risk(s[ev], c[ev], f.threshold)
            rows.append({"outcome": f.outcome, "coverage": cov, "risk": risk})
        df = pd.DataFrame(rows)
        bind = df[df["outcome"] == BINDING]
        out[str(n)] = {"share_binding": float((df["outcome"] == BINDING).mean()),
                       "coverage": _pi(bind["coverage"]), "risk": _pi(bind["risk"]),
                       "share_risk_above_alpha": float((bind["risk"] > alpha).mean()) if len(bind) else None}
    return out


# ------------------------------------------------------------------ S3

def merge_task(p: np.ndarray, y: np.ndarray, task: str) -> tuple[np.ndarray, np.ndarray]:
    if task == "three_class":
        q = np.stack([p[:, 0] + p[:, 1] + p[:, 2], p[:, 3], p[:, 4]], axis=1)
        yy = np.where(np.isin(y, [0, 1, 2]), 0, np.where(y == 3, 1, 2))
    elif task == "afib_vs_rest":
        q = np.stack([1 - p[:, 4], p[:, 4]], axis=1)
        yy = (y == 4).astype(int)
    else:
        raise ValueError(task)
    return q, yy


def s3(p9, y9, rid9, pid9, p10, y10, pe, ye, cfg) -> dict:
    out = {}
    for task in ("three_class", "afib_vs_rest"):
        q9, t9 = merge_task(p9, y9, task)
        q10, t10 = merge_task(p10, y10, task)
        qe, te = merge_task(pe, ye, task)
        c9, c10, ce = q9.argmax(1) == t9, q10.argmax(1) == t10, qe.argmax(1) == te
        fr = fit_all(q9.max(1), c9, rid9, pid9, cfg)
        r = {"alpha": fr["alpha"], "h2_status": fr["h2_status"]}
        for rule in ("a", "b", "c"):
            t = fr[f"rule_{rule}"]["threshold"]
            cv10, rk10 = cov_risk(q10.max(1), c10, t)
            cve, rke = cov_risk(qe.max(1), ce, t)
            r[rule] = {"threshold": t, "fold10_coverage": cv10, "fold10_risk": rk10, "ext_coverage": cve,
                       "ext_risk": rke, "delta_cov": cve - cv10}
        out[task] = r
    return out


# ------------------------------------------------------------------ sensitivities

def temperature_off(lg9, y9, rid9, pid9, lg10, y10, lge, ye, cfg) -> dict:
    p9, p10, pe = (ensemble_proba(list(z), 1.0) for z in (lg9, lg10, lge))
    return _refit_and_transfer(p9, y9, rid9, pid9, p10, y10, pe, ye, cfg, alpha_fixed=None)


def _refit_and_transfer(p9, y9, rid9, pid9, p10, y10, pe, ye, cfg, alpha_fixed: float | None) -> dict:
    s9, c9 = p9.max(1), p9.argmax(1) == y9
    s10, c10 = p10.max(1), p10.argmax(1) == y10
    se, ce = pe.max(1), pe.argmax(1) == ye
    if alpha_fixed is None:
        fr = fit_all(s9, c9, rid9, pid9, cfg)
        taus, alpha = thresholds(fr), fr["alpha"]
        status = fr["h2_status"]
    else:
        from .rules import patient_subsample
        sub = patient_subsample(rid9, pid9, int(cfg["rules"]["rule_b_c_subsample"]["seed"]))
        t = fit_three(s9, c9, s9[sub], c9[sub], alpha_fixed, cfg)
        taus, alpha, status = {k: t[k] for k in ("a", "b", "c")}, alpha_fixed, t["c_outcome"]
    out = {"alpha": alpha, "status": status}
    for rule, t in taus.items():
        cv10, rk10 = cov_risk(s10, c10, t)
        cve, rke = cov_risk(se, ce, t)
        out[rule] = {"threshold": t, "fold10_coverage": cv10, "fold10_risk": rk10, "ext_coverage": cve,
                     "ext_risk": rke, "delta_cov": cve - cv10,
                     "V_ext": (rke - alpha) if rule != "a" and not math.isnan(rke) else None}
    return out


def importance_weighted(f10: pd.DataFrame, ext: pd.DataFrame, taus: dict, alpha: float, b: int) -> dict:
    """w_y = p_fold10(y) / p_Chapman(y), re-estimated in each replicate; weighted Chapman coverage and risk."""
    def stat(d10, de):
        p10 = np.bincount(d10["y"], minlength=5) / len(d10)
        pe = np.bincount(de["y"], minlength=5) / len(de)
        w = (p10 / np.where(pe > 0, pe, np.nan))[de["y"].to_numpy()]
        s, c = de["score"].to_numpy(float), de["correct"].to_numpy(int).astype(bool)
        r = {}
        cov10_a = float((d10["score"].to_numpy(float) >= taus["a"]).mean())
        acc = s >= taus["a"]
        r["delta_cov_a_weighted"] = float(np.sum(w * acc) / np.sum(w)) - cov10_a
        if taus["c"] is not None:
            acc = s >= taus["c"]
            r["V_c_weighted"] = (float(np.sum(w * acc * ~c) / np.sum(w * acc)) - alpha) if acc.any() else np.nan
        return r
    point = stat(f10, ext)
    reps = {k: [] for k in point}
    for ss in _streams(5, b):
        rng = np.random.default_rng(ss)
        st = stat(f10.iloc[rng.integers(0, len(f10), len(f10))], ext.iloc[rng.integers(0, len(ext), len(ext))])
        for k in reps:
            reps[k].append(st[k])
    return {k: {"point": point[k], "ci": _pi(reps[k])} for k in point}


def label_set_correct(ext: pd.DataFrame, other: pd.DataFrame, taus: dict, alpha: float) -> dict:
    multi = other[(other["label_class"] == "multi") & ~other["in_duplicate_pair"]].copy()
    sets = multi["dx_codes"].fillna("").astype(str).apply(lambda s: {SNOMED[c] for c in s.split(";") if c in SNOMED})
    multi["correct"] = [int(p in st) for p, st in zip(multi["pred"], sets)]
    d = pd.concat([ext[["score", "correct"]], multi[["score", "correct"]]], ignore_index=True)
    s, c = d["score"].to_numpy(float), d["correct"].to_numpy(int).astype(bool)
    out = {"n_multi_added": int(len(multi)), "n_total": int(len(d))}
    for r, t in taus.items():
        cov, risk = cov_risk(s, c, t)
        out[r] = {"coverage": cov, "risk": risk, "V": (risk - alpha) if r != "a" and not math.isnan(risk) else None}
    return out


def duplicate_handling(ext: pd.DataFrame, other: pd.DataFrame, taus: dict, alpha: float, group_of: dict) -> dict:
    dups = other[other["in_duplicate_pair"] & (other["y"] >= 0)].copy()
    keep_one = dups.assign(g=dups["record_id"].map(group_of)).sort_values("record_id").groupby("g").head(1)
    out = {}
    for name, add in (("keep_both", dups), ("keep_one_first_record_id", keep_one)):
        d = pd.concat([ext[["score", "correct"]], add[["score", "correct"]]], ignore_index=True)
        s, c = d["score"].to_numpy(float), d["correct"].to_numpy(int).astype(bool)
        out[name] = {"n_added": int(len(add))}
        for r, t in taus.items():
            cov, risk = cov_risk(s, c, t)
            out[name][r] = {"coverage": cov, "risk": risk,
                            "V": (risk - alpha) if r != "a" and not math.isnan(risk) else None}
    return out


def rate_boundary(ext: pd.DataFrame, taus: dict) -> dict:
    y, p = ext["y"].to_numpy(), ext["pred"].to_numpy()
    err = y != p
    rb = err & np.isin(y, list(RATE)) & np.isin(p, list(RATE))
    out = {"all_errors": int(err.sum()), "rate_boundary_share_all": float(rb.sum() / max(err.sum(), 1))}
    if taus.get("c") is not None:
        acc = ext["score"].to_numpy(float) >= taus["c"]
        e = err & acc
        out["rate_boundary_share_accepted_c"] = float((rb & acc).sum() / max(e.sum(), 1))
        out["errors_accepted_c"] = int(e.sum())
    return out


# ------------------------------------------------------------------ driver

def _probs(df: pd.DataFrame) -> np.ndarray:
    return df[[f"p_{c}" for c in CLASSES]].to_numpy(float)


def run_all(ens: Path, frozen: dict, f10: pd.DataFrame, ext: pd.DataFrame, other: pd.DataFrame,
            lg10: np.ndarray, lge: np.ndarray, cfg: PipelineConfig, manifests: Path, b: int) -> dict:
    summ = json.loads((ens / "ensemble_summary.json").read_text())
    z = np.load(ens / "predictions" / "logits.npz")
    f9 = pd.read_csv(ens / "predictions" / "fold9_scores.csv", dtype={"record_id": str, "patient_id": str},
                     float_precision="round_trip")
    lg9, y9 = z["rulefit"], z["rulefit_y"]
    rid9, pid9 = f9["record_id"].to_numpy(), f9["patient_id"].to_numpy()
    p9 = ensemble_proba(list(lg9), float(summ["temperature"]))
    taus, alpha = thresholds(frozen), float(frozen["alpha"])
    mix = np.bincount(f10["y"], minlength=5) / len(f10)

    pm = pd.read_csv(manifests / "ptbxl_manifest.csv")
    pm["record_id"] = pm["ecg_id"].astype(int).astype(str)
    cm = pd.read_csv(manifests / "chapman_manifest.csv", dtype={"record_id": str})
    d10 = f10.merge(pm[["record_id", "age", "sex"]], on="record_id", how="left")
    de = ext.merge(cm[["record_id", "age", "sex"]], on="record_id", how="left")
    for d in (d10, de):
        d["age_band"] = d["age"].apply(age_band)
        d["sex"] = d["sex"].where(d["sex"].isin(["M", "F"]))
    _, g10 = patient_groups(d10["record_id"].astype(str).to_numpy(), d10["patient_id"].astype(str).to_numpy())
    dups = pd.read_csv(manifests / "chapman_duplicates.csv", dtype={"record_id": str})
    res = {
        "label": "exploratory and sensitivity analyses; no confirmatory claim",
        "H3_chapman": h3(de, taus, mix, b, 1, None),
        "H3_fold10": h3(d10, taus, mix, b, 2, g10),
        "S1": s1(other, ext, taus),
        "S2": s2(ext, alpha, cfg),
        "S3": s3(p9, y9, rid9, pid9, _probs(f10), f10["y"].to_numpy(), _probs(ext), ext["y"].to_numpy(), cfg),
        "temperature_off": temperature_off(lg9, y9, rid9, pid9, lg10, f10["y"].to_numpy(), lge, ext["y"].to_numpy(), cfg),
        "alpha_2pct": _refit_and_transfer(p9, y9, rid9, pid9, _probs(f10), f10["y"].to_numpy(), _probs(ext),
                                          ext["y"].to_numpy(), cfg, 0.02),
        "alpha_10pct": _refit_and_transfer(p9, y9, rid9, pid9, _probs(f10), f10["y"].to_numpy(), _probs(ext),
                                           ext["y"].to_numpy(), cfg, 0.10),
        "importance_weighted": importance_weighted(f10, ext, taus, alpha, b),
        "label_set_correct": label_set_correct(ext, other, taus, alpha),
        "duplicate_handling": duplicate_handling(ext, other, taus, alpha,
                                                 dict(zip(dups["record_id"], dups["group_id"]))),
        "rate_boundary": rate_boundary(ext, taus),
    }
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ensemble-run", required=True)
    ap.add_argument("--rules-run", required=True)
    ap.add_argument("--fold10-run", required=True)
    ap.add_argument("--chapman-run", required=True)
    ap.add_argument("--chapman-other-run", required=True)
    ap.add_argument("--manifests", default=str(REPO_ROOT / "manifests"))
    ap.add_argument("--n-boot", type=int, default=None, help="tests only")
    ap.add_argument("--config")
    ap.add_argument("--runs-dir", default=None)
    ap.add_argument("--logs-dir", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    rd = lambda p: pd.read_csv(p, dtype={"record_id": str, "patient_id": str}, float_precision="round_trip")  # noqa: E731
    r10, rc, ro = Path(a.fold10_run), Path(a.chapman_run), Path(a.chapman_other_run)
    files = [r10 / "ptbxl_test_scores.csv", rc / "chapman_scores.csv", ro / "chapman_other_scores.csv",
             r10 / "ptbxl_test_member_logits.npz", rc / "chapman_member_logits.npz",
             Path(a.rules_run) / "rules_fold9.json", Path(a.ensemble_run) / "predictions" / "logits.npz"]
    kw = {k: v for k, v in (("runs_dir", a.runs_dir), ("logs_dir", a.logs_dir)) if v}
    run = runlog.start_run("p5.exploratory", argv=sys.argv if argv is None else argv, input_files=[cfg.path] + files,
                           seed=2000, **kw)
    try:
        other = rd(files[2])
        other["in_duplicate_pair"] = other["in_duplicate_pair"].astype(str).str.lower().isin(["true", "1"])
        res = run_all(Path(a.ensemble_run), json.loads(files[5].read_text()), rd(files[0]), rd(files[1]), other,
                      np.load(files[3])["logits"], np.load(files[4])["logits"], cfg, Path(a.manifests),
                      int(a.n_boot or cfg["bootstrap"]["B"]))
        f = run.dir / "exploratory.json"
        f.write_text(json.dumps(res, indent=2, default=float))
        run.finish("ok", outputs=[f])
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
