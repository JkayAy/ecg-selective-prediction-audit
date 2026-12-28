"""Figure 4 (EXPLORATORY, post hoc, written 25 Nov 2026): model-free share of SR/SB/ST records labelled SB by
heart-rate bin, from the heart-rate audit sample weighted to each dataset's class mix (run P5-20261125-005)."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "runs/P5-20261125-005/secondary_metrics.json"
d = json.loads(src.read_text())["hr_labels_model_free"]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for ds, col, ls, name in (("ptbxl", "#257de0", "-", "PTB-XL"), ("chapman", "#f47230", "--", "Chapman")):
    rows = [r for r in d[ds]["bins"] if r["n_sample"] >= 5]
    lab = [r["bin"].replace("[", "").replace(")", "").replace(", ", "-").replace("100-300", "100+") for r in rows]
    ax.plot(lab, [100 * r["weighted_share_labelled_SB"] for r in rows], ls, color=col, lw=2, marker="o", ms=8, label=name)
ax.set_xlabel("Measured heart rate, beats per minute")
ax.set_ylabel("Labelled SB, % of SR/SB/ST")
ax.set_ylim(-3, 103)
ax.grid(axis="y", color="#dddddd", lw=0.8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.legend(frameon=False)
fig.tight_layout()
out = ROOT / "docs/figures"
for ext in ("png", "pdf"):
    fig.savefig(out / f"fig4_hr_labels.{ext}", dpi=200)
(out / "fig4_hr_labels.caption.md").write_text(
    "Figure 4. Share of records labelled sinus bradycardia among records labelled SR, SB or ST, by measured heart "
    "rate, in the heart-rate audit sample (quality-filtered; manifests/hr_check_records.csv, run P5-20261121-006) "
    "weighted to each dataset's class mix. No model output is used. Bins with fewer than 5 sampled records are not "
    "shown. Post hoc (written after unblinding). Source: run P5-20261125-005.\n")
print("ok", file=sys.stderr)
