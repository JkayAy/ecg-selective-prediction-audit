"""S3 bootstrap intervals (EXPLORATORY; written on 25 Nov 2026, after unblinding).

S3 (pre-registration section 2) was registered with point estimates and rules refitted on fold 9;
its intervals were not part of the locked code. This script applies the registered bootstrap
(p5.confirm.analyse: same seeds, same draws, same widening) to the merged tasks, reusing the locked
functions unchanged. It adds no new method; it is reported as exploratory.

    PYTHONPATH=src python3 scripts/s3_intervals.py --ensemble-run runs/P5-20261124-003 \
        --fold10 runs/P5-20261124-014/ptbxl_test_scores.csv --chapman runs/P5-20261124-018/chapman_scores.csv
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from p5 import runlog  # noqa: E402
from p5.config import load_config  # noqa: E402
from p5.confirm import analyse  # noqa: E402
from p5.exploratory import CLASSES, merge_task  # noqa: E402
from p5.rules import fit_all  # noqa: E402
from p5.train import ensemble_proba  # noqa: E402


def frame(ids: pd.DataFrame, p: np.ndarray, y: np.ndarray, task: str) -> pd.DataFrame:
    q, t = merge_task(p, y, task)
    return pd.DataFrame({"record_id": ids["record_id"].astype(str), "patient_id": ids["patient_id"].astype(str),
                         "score": q.max(1), "correct": (q.argmax(1) == t).astype(int)})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ensemble-run", required=True)
    ap.add_argument("--fold10", required=True)
    ap.add_argument("--chapman", required=True)
    a = ap.parse_args()
    cfg = load_config()
    ens = Path(a.ensemble_run)
    rd = lambda p: pd.read_csv(p, dtype={"record_id": str, "patient_id": str})  # noqa: E731
    f9 = rd(ens / "predictions" / "fold9_scores.csv")
    z = np.load(ens / "predictions" / "logits.npz")
    t = json.loads((ens / "ensemble_summary.json").read_text())["temperature"]
    p9 = ensemble_proba(list(z["rulefit"]), float(t))
    f10, fe = rd(a.fold10), rd(a.chapman)
    pc = [f"p_{c}" for c in CLASSES]
    run = runlog.start_run("scripts.s3_intervals", argv=sys.argv, seed=2000,
                           input_files=[cfg.path, ens / "predictions" / "logits.npz", Path(a.fold10), Path(a.chapman)])
    run.record["label"] = "EXPLORATORY, written after unblinding; registered bootstrap applied to S3 tasks"
    out = {}
    try:
        for task in ("three_class", "afib_vs_rest"):
            g9 = frame(f9, p9, z["rulefit_y"], task)
            g10 = frame(f10, f10[pc].to_numpy(float), f10["y"].to_numpy(), task)
            ge = frame(fe, fe[pc].to_numpy(float), fe["y"].to_numpy(), task)
            frozen = fit_all(g9["score"].to_numpy(), g9["correct"].to_numpy().astype(bool),
                             g9["record_id"].to_numpy(), g9["patient_id"].to_numpy(), cfg)
            res = analyse(g9, g10, ge, frozen, cfg, widen=True)
            res["frozen_fit"] = {k: frozen[k] for k in ("alpha", "Y_points", "h2_status", "ladder")}
            out[task] = res
        f = run.dir / "s3_intervals.json"
        f.write_text(json.dumps(out, indent=2))
        run.finish("ok", outputs=[f])
    except BaseException as exc:
        run.finish("failed", error=repr(exc))
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
