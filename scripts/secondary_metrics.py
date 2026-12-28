"""Pre-registered secondary outcomes (EXPLORATORY CODE; written on 25 Nov 2026, after unblinding).

Pre-registration sections 7 and 11 list these secondary outcomes, but they were not in the locked code:
per-class AUROC and AUPRC; calibration (15-bin reliability, ECE, Brier, slope, intercept); AURC and AUGRC
(normalised by each dataset's no-abstention error) for the primary score and the two secondary scores
(single-model MSP, ensemble mutual information); the oracle threshold; referral workload per 1,000 ECGs;
per-class coverage and risk of rule (c). The definitions follow the frozen note. Also added (post hoc,
labelled as such in the paper): per-class recall, and a model-free label-by-heart-rate table from the
pre-unblinding heart-rate audit sample, weighted to each dataset's class mix.

    PYTHONPATH=src python3 scripts/secondary_metrics.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from p5 import runlog  # noqa: E402
from p5.config import load_config, threshold_grid  # noqa: E402
from p5.exploratory import CLASSES  # noqa: E402
from p5.train import softmax_np  # noqa: E402

ENS = ROOT / "runs/P5-20261124-003"
F10 = ROOT / "runs/P5-20261124-014"
CHA = ROOT / "runs/P5-20261124-018"
RULES = {"a": 0.8243, "b": 0.50, "c": 0.61}  # replaced below by exact values from run -026
B = 1000


def rd(p):
    return pd.read_csv(p, dtype={"record_id": str, "patient_id": str})


def ece(conf, correct, bins=15):
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(conf, edges[1:-1]), 0, bins - 1)
    e, rows = 0.0, []
    for b in range(bins):
        m = idx == b
        if m.any():
            e += m.mean() * abs(correct[m].mean() - conf[m].mean())
            rows.append({"bin": b, "lo": edges[b], "hi": edges[b + 1], "n": int(m.sum()),
                         "mean_conf": float(conf[m].mean()), "accuracy": float(correct[m].mean())})
    return float(e), rows


def slope_intercept(conf, correct):
    c = np.clip(conf, 1e-6, 1 - 1e-6)
    x = np.log(c / (1 - c)).reshape(-1, 1)
    if correct.min() == correct.max():
        return float("nan"), float("nan")
    lr = LogisticRegression(C=1e6, max_iter=1000).fit(x, correct)
    return float(lr.coef_[0, 0]), float(lr.intercept_[0])


def aurc_augrc(conf, correct):
    order = np.argsort(-conf, kind="stable")
    err = np.cumsum(1 - correct[order])
    k = np.arange(1, len(conf) + 1)
    aurc = float(np.mean(err / k))
    augrc = float(np.mean(err / len(conf)))
    e0 = 1 - correct.mean()
    return aurc, augrc, (augrc / e0 if e0 > 0 else float("nan"))


def mi_conf(member_logits, t):
    ps = np.stack([softmax_np(z / t) for z in member_logits])
    pm = ps.mean(0)
    ent = lambda p: -(p * np.log(np.clip(p, 1e-12, 1))).sum(-1)  # noqa: E731
    return -(ent(pm) - ent(ps).mean(0))  # higher = more confident


def metrics(p, y, conf_scores):
    pred = p.argmax(1)
    correct = (pred == y).astype(int)
    conf = p.max(1)
    out = {"n": int(len(y)), "error": float(1 - correct.mean())}
    out["per_class"] = {}
    for k, c in enumerate(CLASSES):
        yk = (y == k).astype(int)
        out["per_class"][c] = {"n": int(yk.sum()), "recall": float(correct[y == k].mean()) if yk.any() else None,
                               "auroc": float(roc_auc_score(yk, p[:, k])) if 0 < yk.sum() < len(y) else None,
                               "auprc": float(average_precision_score(yk, p[:, k])) if yk.any() else None,
                               "prevalence": float(yk.mean())}
    e, rel = ece(conf, correct)
    s, i = slope_intercept(conf, correct)
    onehot = np.eye(len(CLASSES))[y]
    out["calibration"] = {"ece_15": e, "brier_multiclass": float(((p - onehot) ** 2).sum(1).mean()),
                          "slope": s, "intercept": i, "reliability": rel}
    out["selective"] = {}
    for name, sc in conf_scores.items():
        aurc, augrc, augrc_n = aurc_augrc(sc, correct)
        out["selective"][name] = {"aurc": aurc, "augrc": augrc, "augrc_normalised": augrc_n}
    return out, conf, correct, pred


def boot(p, y, conf_scores, seed):
    rng = np.random.default_rng(seed)
    acc = {"ece": [], "brier": [], "augrc_n_primary": [], "macro_auroc": []}
    n = len(y)
    for _ in range(B):
        ix = rng.integers(0, n, n)
        pp, yy = p[ix], y[ix]
        cor = (pp.argmax(1) == yy).astype(int)
        acc["ece"].append(ece(pp.max(1), cor)[0])
        acc["brier"].append(((pp - np.eye(len(CLASSES))[yy]) ** 2).sum(1).mean())
        acc["augrc_n_primary"].append(aurc_augrc(conf_scores["ensemble_msp"][ix], cor)[2])
        acc["macro_auroc"].append(np.mean([roc_auc_score(yy == k, pp[:, k]) for k in range(len(CLASSES))
                                           if 0 < (yy == k).sum() < n]))
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in acc.items()}


def rule_table(conf, correct, y, thresholds):
    rows = {}
    for r, t in thresholds.items():
        acc = conf >= t
        rows[r] = {"threshold": t, "coverage": float(acc.mean()),
                   "selective_risk": float(1 - correct[acc].mean()) if acc.any() else None,
                   "referrals_per_1000": float(1000 * (1 - acc.mean())),
                   "per_class": {c: {"coverage": float(acc[y == k].mean()),
                                     "risk": float(1 - correct[acc & (y == k)].mean()) if (acc & (y == k)).any() else None}
                                 for k, c in enumerate(CLASSES)}}
    return rows


def oracle(conf, correct, grid, alpha, min_n=100):
    """Registered oracle (prereg section 6): threshold chosen with the evaluation set's own labels to meet alpha
    exactly, i.e. the largest coverage (cut only where the score changes, at least min_n accepted) whose realised
    selective risk is <= alpha. Continuous, not restricted to the rule grid. Non-deployable reference.
    The grid-restricted version (v1 of this script, run P5-20261125-005) is also reported for comparison."""
    order = np.argsort(-conf, kind="stable")
    s, e = conf[order], np.cumsum(1 - correct[order])
    k = np.arange(1, len(s) + 1)
    cut_ok = np.r_[s[1:] < s[:-1], True]  # a cut after position i keeps all ties together
    risk = e / k
    ok = cut_ok & (k >= min_n) & (risk <= alpha)
    res = {"alpha": alpha}
    if ok.any():
        i = int(np.max(np.nonzero(ok)[0]))
        res.update({"status": "ok", "threshold": float(s[i]), "coverage": float(k[i] / len(s)),
                    "selective_risk": float(risk[i]), "n_accepted": int(k[i])})
    else:
        res["status"] = "not attainable"
    g = None
    for t in grid:  # grid-restricted variant, strict to loose
        acc = conf >= t
        if acc.sum() < min_n:
            continue
        if 1 - correct[acc].mean() <= alpha:
            g = t
        else:
            break
    res["grid_restricted"] = ({"status": "not attainable"} if g is None else
                              {"status": "ok", "threshold": g, "coverage": float((conf >= g).mean()),
                               "selective_risk": float(1 - correct[conf >= g].mean())})
    return res


def hr_table(counts):
    hr = pd.read_csv(ROOT / "manifests/hr_check_records.csv")
    hr = hr[(hr.quality_ok == 1) & hr.label_class.isin(["SR", "SB", "ST"])]
    bins = [0, 45, 50, 55, 60, 65, 70, 100, 300]
    hr["bin"] = pd.cut(hr.hr_bpm, bins, right=False)
    out = {}
    for ds, g in hr.groupby("dataset"):
        w = {c: counts[ds][c] / max(1, (g.label_class == c).sum()) for c in ("SR", "SB", "ST")}
        g = g.assign(w=g.label_class.map(w))
        rows = []
        for b, gb in g.groupby("bin", observed=False):
            tot = gb.w.sum()
            rows.append({"bin": str(b), "n_sample": int(len(gb)),
                         "n_sample_SB": int((gb.label_class == "SB").sum()),
                         "weighted_share_labelled_SB": float(gb[gb.label_class == "SB"].w.sum() / tot) if tot > 0 else None})
        sr = g[g.label_class == "SR"]
        out[ds] = {"bins": rows, "share_SR_below_60": float((sr.hr_bpm < 60).mean()),
                   "share_SB_50_to_60": float(((g[g.label_class == "SB"].hr_bpm >= 50) &
                                               (g[g.label_class == "SB"].hr_bpm < 60)).mean()),
                   "n_quality_ok": {c: int((g.label_class == c).sum()) for c in ("SR", "SB", "ST")}}
    return out


def main() -> int:
    cfg = load_config()
    conf_run = json.loads((ROOT / "runs/P5-20261124-026/confirmatory.json").read_text())
    t = float(json.loads((ENS / "ensemble_summary.json").read_text())["temperature"])
    pf = conf_run.get("point_frozen") or conf_run.get("frozen", {})
    thr = {r: float(pf[r]["threshold"]) for r in ("a", "b", "c")} if pf and "a" in pf else RULES
    run = runlog.start_run("scripts.secondary_metrics", argv=sys.argv, seed=2000,
                           input_files=[cfg.path, F10 / "ptbxl_test_member_logits.npz",
                                        CHA / "chapman_member_logits.npz", ROOT / "manifests/hr_check_records.csv",
                                        ROOT / "runs/P5-20261124-026/confirmatory.json"])
    run.record["label"] = "EXPLORATORY CODE written after unblinding: pre-registered secondary outcomes + post hoc HR table; v2 oracle continuous as registered (supersedes grid-restricted oracle of P5-20261125-005)"
    try:
        out = {"thresholds": thr, "temperature": t, "bootstrap_B": B}
        counts = {}
        for name, d, f in (("ptbxl_fold10", F10, "ptbxl_test_member_logits.npz"),
                           ("chapman", CHA, "chapman_member_logits.npz")):
            z = np.load(d / f)
            ml = list(z["logits"])
            y = z["y"].astype(int)
            p = np.mean([softmax_np(m / t) for m in ml], 0)
            scores = {"ensemble_msp": p.max(1), "single_model_msp_seed0": softmax_np(ml[0] / t).max(1),
                      "ensemble_neg_mutual_information": mi_conf(ml, t)}
            m, conf, correct, pred = metrics(p, y, scores)
            m["ci95"] = boot(p, y, scores, np.random.SeedSequence([2000, 60, len(y)]))
            m["rules"] = rule_table(conf, correct, y, thr)
            m["oracle"] = {f"alpha_{a}": oracle(conf, correct, threshold_grid(cfg), a) for a in (0.05, 0.02)}
            m["confusion"] = pd.crosstab(pd.Series(y, name="true"), pd.Series(pred, name="pred")).to_dict()
            out[name] = m
            counts[name] = {c: int((y == k).sum()) for k, c in enumerate(CLASSES)}
        man = pd.read_csv(ROOT / "manifests/ptbxl_manifest.csv")
        allp = man[man.label_class.isin(CLASSES)].label_class.value_counts().to_dict()
        out["hr_labels_model_free"] = hr_table({"ptbxl": allp, "chapman": counts["chapman"]})
        f = run.dir / "secondary_metrics.json"
        f.write_text(json.dumps(out, indent=2, default=str))
        run.finish("ok", outputs=[f])
        print(run.dir)
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
