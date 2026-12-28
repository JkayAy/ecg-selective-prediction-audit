"""Load preprocessed split arrays, with the held-out guard.

Fold 10 (``ptbxl_test``) and ``chapman`` cannot be loaded until the matching
lock files exist and verify (``p5.lock.require_lock``). Tests pass
``lock_dir`` explicitly to exercise the guard.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import REPO_ROOT
from .lock import LOCK_DIR, require_lock

ARRAY_DIR = REPO_ROOT / "data" / "arrays"


@dataclass(frozen=True)
class Split:
    name: str
    x: np.ndarray
    y: np.ndarray
    record_id: np.ndarray
    patient_id: np.ndarray
    extra: dict | None = None  # chapman_other: label_class, dx_codes, in_duplicate_pair

    def __len__(self) -> int:
        return len(self.y)


def load_split(name: str, array_dir: str | Path = ARRAY_DIR, lock_dir: str | Path = LOCK_DIR) -> Split:
    require_lock(name, lock_dir)
    with np.load(Path(array_dir) / f"{name}.npz", allow_pickle=False) as z:
        extra = {k: z[k] for k in ("label_class", "dx_codes", "in_duplicate_pair") if k in z.files}
        s = Split(name, z["x"], z["y"], z["record_id"], z["patient_id"], extra or None)
    if s.x.ndim != 3 or s.x.shape[0] != len(s.y):
        raise ValueError(f"{name}: bad array shapes {s.x.shape} / {s.y.shape}")
    return s
