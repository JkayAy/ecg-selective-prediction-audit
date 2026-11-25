"""Per-class selective risk of rule (c) by sex on Chapman, with bootstrap CIs (POST HOC, written 25 Nov 2026 after
unblinding, in response to the third hostile review). Records resampled, B = 2,000, SeedSequence([2000, 80])."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from p5 import runlog  # noqa: E402
from p5.exploratory import CLASSES  # noqa: E402

ch = pd.read_csv(ROOT / "runs/P5-20261124-018/chapman_scores.csv", dtype={"record_id": str})
cm = pd.read_csv(ROOT / "manifests/chapman_manifest.csv", dtype={"record_id": str})
ch = ch.merge(cm[["record_id", "sex"]], on="record_id", how="left").dropna(subset=["sex"]).reset_index(drop=True)
t = float(json.loads((ROOT / "runs/P5-20261124-026/confirmatory.json").read_text())["point_frozen"]["c"]["threshold"])
run = runlog.start_run("scripts.h3_perclass_sex", argv=sys.argv, seed=2000,
                       input_files=[ROOT / "runs/P5-20261124-018/chapman_scores.csv", ROOT / "manifests/chapman_manifest.csv"])
run.record["label"] = "POST HOC: per-class selective risk by sex, rule (c), Chapman"


def stat(d):
    acc = d.score.to_numpy() >= t
    out = {}
    for j, c in enumerate(CLASSES):
        for sx in ("F", "M"):
            m = (d.y.to_numpy() == j) & (d.sex.to_numpy() == sx) & acc
            out[(c, sx)] = 1 - d.correct.to_numpy()[m].mean() if m.any() else np.nan
        out[(c, "F minus M")] = out[(c, "F")] - out[(c, "M")]
    return out


try:
    pt = stat(ch)
    reps = {k: [] for k in pt}
    for ss in np.random.SeedSequence([2000, 80]).spawn(2000):
        st = stat(ch.iloc[np.random.default_rng(ss).integers(0, len(ch), len(ch))])
        for k in reps:
            reps[k].append(st[k])
    share_sb = {sx: float((ch[ch.sex == sx].y == 1).mean()) for sx in ("F", "M")}
    res = {"threshold_c": t, "share_SB_of_records": share_sb,
           "per_class_risk": [{"class": k[0], "group": k[1], "point": float(v),
                               "lo": float(np.nanpercentile(reps[k], 2.5)), "hi": float(np.nanpercentile(reps[k], 97.5))}
                              for k, v in pt.items()]}
    f = run.dir / "h3_perclass_sex.json"
    f.write_text(json.dumps(res, indent=1))
    run.finish("ok", outputs=[f])
    print(run.dir)
    for e in res["per_class_risk"]:
        print(e["class"], e["group"], round(100 * e["point"], 2), round(100 * e["lo"], 2), round(100 * e["hi"], 2))
    print(share_sb)
except BaseException as exc:
    run.finish("failed", error=repr(exc))
    raise
