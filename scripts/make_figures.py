"""Figures and tables for Paper 5 from logged runs only (descriptive; no new estimation).

Each figure/table names its source runs in its caption file. Palette: default categorical slots
1 (blue #257de0, PTB-XL fold 10) and 2 (orange #f47230, Chapman), plus line style for a second
encoding; sequential blue ramp for confusion matrices.

    PYTHONPATH=src python3 scripts/make_figures.py
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from p5 import runlog  # noqa: E402
from p5.exploratory import CLASSES, merge_task  # noqa: E402

R = ROOT / "runs"
OUT = ROOT / "docs" / "figures"
TAB = ROOT / "docs" / "tables"
BLUE, ORANGE, INK, MUTED = "#257de0", "#f47230", "#1f1f1f", "#6b6b6b"
SEQ = LinearSegmentedColormap.from_list("seqblue", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
SRC = {"fold10_A": "P5-20261124-014", "chapman_A": "P5-20261124-018", "rules_A": "P5-20261124-004",
       "conf_A": "P5-20261124-026", "conf_B": "P5-20261124-027", "conf_CW": "P5-20261125-001",
       "conf_VAL": "P5-20261125-002", "s3": "P5-20261125-003", "expl": "P5-20261124-028"}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "legend.frameon": False})


def rd(run: str, name: str) -> pd.DataFrame:
    return pd.read_csv(R / run / name, dtype={"record_id": str, "patient_id": str})


def rc_curve(score: np.ndarray, correct: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    o = np.argsort(-score)
    err = np.cumsum(~correct[o])
    n = np.arange(1, len(o) + 1)
    return n / len(o), err / n


def save(fig, name: str, caption: str, outputs: list) -> None:
    for ext in ("png", "pdf"):
        p = OUT / f"{name}.{ext}"
        fig.savefig(p, dpi=300, bbox_inches="tight")
        outputs.append(p)
    (OUT / f"{name}.caption.md").write_text(caption + "\n")
    outputs.append(OUT / f"{name}.caption.md")
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    run = runlog.start_run("scripts.make_figures", argv=sys.argv, seed=None,
                           input_files=[R / SRC["fold10_A"] / "ptbxl_test_scores.csv",
                                        R / SRC["chapman_A"] / "chapman_scores.csv",
                                        R / SRC["rules_A"] / "rules_fold9.json", ROOT / "manifests" / "hr_check_records.csv"])
    outputs: list = []
    f10, fe = rd(SRC["fold10_A"], "ptbxl_test_scores.csv"), rd(SRC["chapman_A"], "chapman_scores.csv")
    rules = json.loads((R / SRC["rules_A"] / "rules_fold9.json").read_text())
    pc = [f"p_{c}" for c in CLASSES]

    # ---- Figure 1: risk-coverage curves, five-class and three-class
    s3 = json.loads((R / SRC["s3"] / "s3_intervals.json").read_text())["three_class"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=False)
    for ax, task in zip(axes, ("five_class", "three_class")):
        for d, col, ls, lab in ((f10, BLUE, "-", "PTB-XL fold 10 (n = 2,047)"), (fe, ORANGE, "--", "Chapman (n = 34,325)")):
            if task == "five_class":
                s, c = d["score"].to_numpy(), d["correct"].to_numpy().astype(bool)
                taus = {k: rules[f"rule_{k}"]["threshold"] for k in "abc"}
            else:
                q, t = merge_task(d[pc].to_numpy(), d["y"].to_numpy(), "three_class")
                s, c = q.max(1), q.argmax(1) == t
                taus = {k: s3["point_frozen"][k]["threshold"] for k in "abc"}
            cov, risk = rc_curve(s, c)
            ax.plot(cov * 100, risk * 100, color=col, ls=ls, lw=2, label=lab)
            for k, m in (("a", "o"), ("c", "s")):
                acc = s >= taus[k]
                ax.plot(acc.mean() * 100, (~c[acc]).mean() * 100, m, color=col, ms=6, mec="white", mew=1.2)
        alpha = rules["alpha"] if task == "five_class" else s3["alpha"]
        ax.axhline(alpha * 100, color=MUTED, lw=1, ls=":")
        ax.text(45, alpha * 100, f"target {alpha * 100:.0f}%", color=MUTED, va="bottom", fontsize=8)
        ax.set_xlim(0, 101)
        ax.set_xlabel("Coverage (% of records accepted)")
        ax.set_ylabel("Selective risk (% errors among accepted)")
        ax.set_title("Five-class task (primary)" if task == "five_class" else "Three-class task (S3 i: SR+SB+ST merged)",
                     fontsize=9, color=INK, loc="left")
    axes[0].legend(loc="upper left", fontsize=8)
    axes[1].text(98, axes[1].get_ylim()[1] * 0.95, "circle = rule (a), square = rule (c)\nat frozen fold-9 thresholds",
                 ha="right", va="top", fontsize=7.5, color=MUTED)
    save(fig, "fig1_risk_coverage",
         "Figure 1. Risk-coverage curves of ensemble A on PTB-XL fold 10 (blue, solid) and Chapman (orange, dashed), "
         "for the five-class task (left) and the three-class task with SR, SB and ST merged (right). Markers show the "
         f"thresholds frozen on fold 9 for rule (a) (circle) and rule (c) (square). Sources: runs {SRC['fold10_A']}, "
         f"{SRC['chapman_A']}, {SRC['rules_A']}, {SRC['s3']}.", outputs)

    # ---- Figure 2: row-normalised confusion matrices
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
    for ax, d, title in ((axes[0], f10, "PTB-XL fold 10"), (axes[1], fe, "Chapman")):
        m = pd.crosstab(d["y"], d["pred"]).reindex(index=range(5), columns=range(5)).fillna(0).to_numpy()
        rn = m / m.sum(1, keepdims=True)
        ax.imshow(rn, cmap=SEQ, vmin=0, vmax=1)
        for i in range(5):
            for j in range(5):
                ax.text(j, i, f"{rn[i, j]:.2f}\n({int(m[i, j]):,})", ha="center", va="center", fontsize=6.5,
                        color="white" if rn[i, j] > 0.55 else INK)
        ax.set_xticks(range(5), CLASSES)
        ax.set_yticks(range(5), CLASSES)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Reference label")
        ax.grid(False)
        ax.set_title(f"{title} (n = {len(d):,})", fontsize=9, color=INK, loc="left")
    save(fig, "fig2_confusion",
         "Figure 2. Row-normalised confusion matrices of ensemble A (no abstention) on PTB-XL fold 10 and Chapman; "
         f"cells show the row proportion and the count. Sources: runs {SRC['fold10_A']}, {SRC['chapman_A']}.", outputs)

    # ---- Figure 3: heart rate vs predicted SB (mechanism)
    h = pd.read_csv(ROOT / "manifests" / "hr_check_records.csv", dtype={"record_id": str})
    h = h[h["quality_ok"].astype(str).str.lower().isin(["true", "1"])]
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    bins = np.arange(35, 105, 5)
    for ds, d, col, ls, lab in (("ptbxl", f10, BLUE, "-", "PTB-XL fold 10"), ("chapman", fe, ORANGE, "--", "Chapman")):
        m = h[(h["dataset"] == ds) & h["label_class"].isin(["SR", "SB"])].merge(d[["record_id", "pred"]], on="record_id")
        cen, val, nn = [], [], []
        for lo in bins[:-1]:
            g = m[(m["hr_bpm"] >= lo) & (m["hr_bpm"] < lo + 5)]
            if len(g) >= 5:
                cen.append(lo + 2.5)
                val.append((g["pred"] == 1).mean() * 100)
                nn.append(len(g))
        ax.plot(cen, val, color=col, ls=ls, lw=2, marker="o", ms=4, label=f"{lab} (n = {sum(nn)})")
    ax.axvline(60, color=MUTED, lw=1, ls=":")
    ax.text(60.8, 90, "60 bpm", color=MUTED, fontsize=8)
    ax.set_xlabel("Measured heart rate (bpm), 5-bpm bins with >= 5 records")
    ax.set_ylabel("Predicted SB (%)")
    ax.set_ylim(-3, 103)
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("SR- and SB-labelled records: model output by heart rate", fontsize=9, color=INK, loc="left")
    save(fig, "fig3_heart_rate",
         "Figure 3. Share of records predicted SB by ensemble A against measured heart rate, among records labelled SR "
         "or SB in the heart-rate audit sample (quality-filtered; manifests/hr_check_records.csv, run P5-20261121-006) "
         "that fall in PTB-XL fold 10 or the Chapman analysis set. Bins with fewer than 5 records are not shown. "
         f"Sources: runs {SRC['fold10_A']}, {SRC['chapman_A']}.", outputs)

    # ---- Table 2: confirmatory and replicate results
    rows = []
    for key, lab in (("conf_A", "Ensemble A (confirmatory)"), ("conf_B", "Ensemble B (training-variance replicate)"),
                     ("conf_CW", "Class-weighted training (sensitivity)"), ("conf_VAL", "Validated-only training (sensitivity)")):
        r = json.loads((R / SRC[key] / "confirmatory.json").read_text())
        f = lambda x: "n/a" if x is None else f"{100 * x:.2f}"  # noqa: E731
        h1, h2, d1 = r["H1"], r["H2"], r.get("H2_deviation_D1", {})
        ci = lambda b: f"[{f(b['confirmatory']['lo'])}, {f(b['confirmatory']['hi'])}]" if "confirmatory" in b else ""  # noqa: E731
        rows.append(f"| {lab} | {f(h1['point'])} {ci(h1)} | {h1['outcome'].split(':')[0]} | "
                    f"{h2['outcome'].split(':')[0]} ({100 * r.get('H2_excluded_share', 0):.1f}% excl.) | "
                    f"{f(d1.get('point'))} {ci(d1)} | {d1.get('outcome', 'n/a').split(':')[0]} | {SRC[key]} |")
    t2 = ("| Model | delta_cov(a), points [95% CI, widened] | H1 | H2 as registered | V(c) under D1, points [95% CI] | "
          "H2 under D1 | Run |\n|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    (TAB / "table3_hypothesis_tests_autogen.md").write_text(t2)
    outputs.append(TAB / "table3_hypothesis_tests_autogen.md")

    # ---- Table 4: H3 (class-standardised abstention by subgroup, rule (c))
    ex = json.loads((R / SRC["expl"] / "exploratory.json").read_text())
    lines = ["| Dataset | Variable | Level | n | Abstention, class-standardised % [95% CI] | Selective risk % [95% CI] | "
             "Classes with < 50 records |", "|---|---|---|---|---|---|---|"]
    for dsk, dsl in (("H3_fold10", "PTB-XL fold 10"), ("H3_chapman", "Chapman")):
        h3 = ex[dsk]
        est = {(e["rule"], e["variable"], e["level"], e["quantity"]): e for e in h3["estimates"]}
        for var in ("age_band", "sex"):
            for lev, info in h3[var]["levels"].items():
                a = est.get(("c", var, lev, "abstention_std"))
                s = est.get(("c", var, lev, "selective_risk"))
                fmt = lambda e: "n/a" if not e or e["point"] is None or (isinstance(e["point"], float) and np.isnan(e["point"])) else (  # noqa: E731
                    f"{100 * e['point']:.1f} [{100 * e['ci']['lo']:.1f}, {100 * e['ci']['hi']:.1f}]" if e["ci"] else f"{100 * e['point']:.1f}")
                lines.append(f"| {dsl} | {var.replace('_', ' ')} | {lev} | {info['n']:,} | {fmt(a)} | {fmt(s)} | "
                             f"{', '.join(info['unreliable_classes']) or 'none'} |")
    (TAB / "table5_h3_subgroups.md").write_text("\n".join(lines) + f"\n\nSource: run {SRC['expl']} (rule (c), frozen threshold). "
                                                 "Class-standardised to the fold-10 class mix. Exploratory.\n")
    outputs.append(TAB / "table5_h3_subgroups.md")
    run.finish("ok", outputs=outputs)
    print("written:", len(outputs), "files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
