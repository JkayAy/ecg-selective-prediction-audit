"""H3 subgroup differences with bootstrap CIs (EXPLORATORY CODE, written 25 Nov 2026 after unblinding).

Pre-registration H3: "differences are given with bootstrap CIs". The locked code (run P5-20261124-028) reports
per-level estimates only; this script adds the registered differences (F minus M; each age band minus 40-64) for
class-standardised abstention and selective risk, for rules (a), (b), (c). Post hoc addition (labelled as such):
class-standardised selective risk = per-class risk among accepted records, averaged with the fold-10 class mix.
Resampling: PTB-XL by patient (as in the locked H3), Chapman by record. B = 2,000, streams SeedSequence([2000, 70, j]).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from p5 import runlog  # noqa: E402
from p5.exploratory import CLASSES  # noqa: E402

B = 2000
REF_AGE = "40-64"


def band(a):
    a = pd.to_numeric(a, errors="coerce")
    out = pd.Series(np.nan, index=a.index, dtype=object)
    out[(a >= 0) & (a < 40)] = "<40"
    out[(a >= 40) & (a < 65)] = "40-64"
    out[(a >= 65) & (a < 90)] = "65-89"
    out[(a >= 90) & (a <= 300)] = "90+"
    return out


def load():
    f10 = pd.read_csv(ROOT / "runs/P5-20261124-014/ptbxl_test_scores.csv", dtype={"record_id": str, "patient_id": str})
    pm = pd.read_csv(ROOT / "manifests/ptbxl_manifest.csv")
    pm["record_id"] = pm.ecg_id.astype(int).astype(str)
    f10 = f10.merge(pm[["record_id", "age", "sex"]], on="record_id", how="left")
    f10["sex"] = f10["sex"].map({0: "M", 1: "F", "M": "M", "F": "F", "0": "M", "1": "F"}).fillna(f10["sex"])
    ch = pd.read_csv(ROOT / "runs/P5-20261124-018/chapman_scores.csv", dtype={"record_id": str, "patient_id": str})
    cm = pd.read_csv(ROOT / "manifests/chapman_manifest.csv", dtype={"record_id": str})
    cm.loc[(pd.to_numeric(cm.age, errors="coerce") < 0) | (pd.to_numeric(cm.age, errors="coerce") > 120), "age"] = np.nan
    ch = ch.merge(cm[["record_id", "age", "sex"]], on="record_id", how="left")
    for d in (f10, ch):
        d["age_band"] = band(d["age"])
    return f10, ch


def stats(d, taus, mix):
    r = {}
    y = d["y"].to_numpy()
    cor = d["correct"].to_numpy().astype(bool)
    sc = d["score"].to_numpy(float)
    for rule, t in taus.items():
        acc = sc >= t
        for var in ("sex", "age_band"):
            vals = d[var].to_numpy()
            lv = {}
            for lev in pd.unique(vals[pd.notna(vals)]):
                m = vals == lev
                ab = np.array([1 - acc[m & (y == j)].mean() if (m & (y == j)).any() else np.nan for j in range(5)])
                rk = np.array([1 - cor[m & acc & (y == j)].mean() if (m & acc & (y == j)).any() else np.nan for j in range(5)])
                ok_a, ok_r = ~np.isnan(ab), ~np.isnan(rk)
                lv[lev] = {"abstention_std": np.sum(mix[ok_a] * ab[ok_a]) / mix[ok_a].sum(),
                           "risk_crude": 1 - cor[m & acc].mean() if (m & acc).any() else np.nan,
                           "risk_std": np.sum(mix[ok_r] * rk[ok_r]) / mix[ok_r].sum() if ok_r.any() else np.nan}
                for q, v in lv[lev].items():
                    r[(rule, var, str(lev), q)] = float(v)
            pairs = [("F", "M")] if var == "sex" else [(lev, REF_AGE) for lev in ("<40", "65-89", "90+") if lev in lv]
            for a_, b_ in pairs:
                if a_ in lv and b_ in lv:
                    for q in ("abstention_std", "risk_crude", "risk_std"):
                        r[(rule, var, f"{a_} minus {b_}", q)] = float(lv[a_][q] - lv[b_][q])
    return r


def run_one(d, taus, mix, cluster, key):
    point = stats(d, taus, mix)
    reps = {k: [] for k in point}
    for j, ss in enumerate(np.random.SeedSequence([2000, 70, key]).spawn(B)):
        rng = np.random.default_rng(ss)
        if cluster is None:
            idx = rng.integers(0, len(d), len(d))
        else:
            pick = rng.integers(0, len(cluster), len(cluster))
            idx = np.concatenate([cluster[i] for i in pick])
        st = stats(d.iloc[idx].reset_index(drop=True), taus, mix)
        for k in reps:
            reps[k].append(st.get(k, np.nan))
    out = []
    for k, v in point.items():
        a = np.array(reps[k], float)
        a = a[~np.isnan(a)]
        out.append({"rule": k[0], "variable": k[1], "level": k[2], "quantity": k[3], "point": v,
                    "lo": float(np.percentile(a, 2.5)) if len(a) else None,
                    "hi": float(np.percentile(a, 97.5)) if len(a) else None, "n_rep": int(len(a))})
    return out


def main() -> int:
    conf = json.loads((ROOT / "runs/P5-20261124-026/confirmatory.json").read_text())
    taus = {r: float(conf["point_frozen"][r]["threshold"]) for r in ("a", "b", "c")}
    f10, ch = load()
    mix = np.bincount(f10["y"], minlength=5) / len(f10)
    run = runlog.start_run("scripts.h3_differences", argv=sys.argv, seed=2000,
                           input_files=[ROOT / "runs/P5-20261124-014/ptbxl_test_scores.csv",
                                        ROOT / "runs/P5-20261124-018/chapman_scores.csv",
                                        ROOT / "manifests/ptbxl_manifest.csv", ROOT / "manifests/chapman_manifest.csv",
                                        ROOT / "runs/P5-20261124-026/confirmatory.json"])
    run.record["label"] = ("EXPLORATORY CODE written after unblinding: registered H3 differences with bootstrap CIs; "
                           "class-standardised selective risk is post hoc")
    try:
        f10 = f10.reset_index(drop=True)
        groups = [g.to_numpy() for _, g in f10.groupby("patient_id").groups.items()]
        res = {"thresholds": taus, "B": B, "fold10_class_mix": mix.tolist(),
               "missing": {"fold10_age": int(f10.age_band.isna().sum()), "fold10_sex": int(f10.sex.isna().sum()),
                           "chapman_age": int(ch.age_band.isna().sum()), "chapman_sex": int(ch.sex.isna().sum())},
               "fold10": run_one(f10, taus, mix, [np.asarray(g) for g in groups], 1),
               "chapman": run_one(ch.reset_index(drop=True), taus, mix, None, 2)}
        f = run.dir / "h3_differences.json"
        f.write_text(json.dumps(res, indent=1))
        run.finish("ok", outputs=[f])
        print(run.dir)
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
