"""Load the pinned pipeline config and compute its hashes.

Two hashes are recorded for every run:

* ``file_sha256``: SHA-256 of the config file bytes (what the lock step hashes);
* ``canonical_sha256``: SHA-256 of the JSON re-serialised with sorted keys and no
  whitespace, so a pure formatting change is visible as a file change but not as
  a content change.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "configs" / "pipeline_v1.0.json"


@dataclass(frozen=True)
class PipelineConfig:
    path: Path
    raw: dict[str, Any]
    file_sha256: str
    canonical_sha256: str

    def __getitem__(self, key: str) -> Any:
        return self.raw[key]


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def load_config(path: str | Path | None = None) -> PipelineConfig:
    p = Path(path) if path is not None else DEFAULT_CONFIG
    data = p.read_bytes()
    raw = json.loads(data.decode("utf-8"))
    _validate(raw)
    return PipelineConfig(
        path=p,
        raw=raw,
        file_sha256=hashlib.sha256(data).hexdigest(),
        canonical_sha256=hashlib.sha256(canonical_json(raw).encode()).hexdigest(),
    )


def threshold_grid(cfg: PipelineConfig | dict) -> list[float]:
    """Grid tau from strict to loose, rounded to 2 dp (0.99, 0.98, ..., 0.40)."""
    g = (cfg.raw if isinstance(cfg, PipelineConfig) else cfg)["rules"]["grid"]
    n = int(g["n"])
    vals = [round(g["start"] - i * g["step"], 2) for i in range(n)]
    if vals[-1] != round(g["stop"], 2):
        raise ValueError(f"grid does not end at stop: {vals[-1]} != {g['stop']}")
    return vals


def _validate(raw: dict[str, Any]) -> None:
    classes = raw["data"]["classes"]
    if classes != ["SR", "SB", "ST", "SA", "AFIB"]:
        raise ValueError("class order must be SR, SB, ST, SA, AFIB")
    if raw["model"]["n_classes"] != len(classes):
        raise ValueError("model.n_classes must match data.classes")
    if len(raw["data"]["lead_order"]) != raw["model"]["in_channels"]:
        raise ValueError("lead_order length must equal model.in_channels")
    roles = raw["data"]["ptbxl"]["fold_roles"]
    folds = [f for v in roles.values() for f in v]
    if sorted(folds) != list(range(1, 11)):
        raise ValueError("fold roles must use each fold 1..10 exactly once")
    if raw["ensembles"]["A"]["seeds"] != [0, 1, 2, 3, 4]:
        raise ValueError("ensemble A seeds are fixed by the pre-registration as 0..4")
    threshold_grid(raw)


def verify_pinned_inputs(cfg: PipelineConfig, root: Path = REPO_ROOT) -> None:
    """Raise if a pinned input (label map, manifests) differs from the hash in the config."""
    for rel, h in cfg["pinned_inputs_sha256"].items():
        got = hashlib.sha256((root / rel).read_bytes()).hexdigest()
        if got != h:
            raise ValueError(f"pinned input changed: {rel} ({got} != {h})")
