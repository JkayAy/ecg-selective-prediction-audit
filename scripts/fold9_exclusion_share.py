"""Share of bootstrap replicates in which rule (c) is not binding, using fold-9 data only.

Reproduces steps 1 and 4 of the registered bootstrap (section 8) with the registered seeds
(SeedSequence(2000).spawn(2000)), on the frozen ensemble-A fold-9 scores. No fold-10 or
Chapman data are read. Run on the pod on 24 Nov 2026 (P5-20261124-003 scores):
result {'binding': 1877, 'not_binding': 123} -> 6.15% excluded > 2.5% limit.

    PYTHONPATH=src python3 scripts/fold9_exclusion_share.py runs/<ensemble A>/predictions/fold9_scores.csv
"""
import collections
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from p5.config import load_config  # noqa: E402
from p5.confirm import fit_three, patient_groups  # noqa: E402

cfg = load_config()
f9 = pd.read_csv(sys.argv[1], dtype={"record_id": str, "patient_id": str})
s9, c9 = f9.score.to_numpy(float), f9.correct.to_numpy(int).astype(bool)
_, g9 = patient_groups(f9.record_id.to_numpy(), f9.patient_id.to_numpy())
out = []
for ss in np.random.SeedSequence(int(cfg["bootstrap"]["seed_sequence"])).spawn(int(cfg["bootstrap"]["B"])):
    rng = np.random.default_rng(ss)
    pick = rng.integers(0, len(g9), len(g9))
    a = np.concatenate([g9[i] for i in pick])
    sub = np.array([g9[i][int(rng.integers(len(g9[i])))] for i in pick])
    out.append(fit_three(s9[a], c9[a], s9[sub], c9[sub], 0.05, cfg)["c_outcome"])
print(collections.Counter(out))
