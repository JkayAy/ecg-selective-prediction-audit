"""Read 12-lead signals from the PTB-XL and Chapman zips and preprocess them.

Pre-registration v1.0, section 7 ("Data in"):

* PTB-XL ``records100``: 100 Hz, 1,000 samples, 12 leads, WFDB format 16.
* Chapman: 500 Hz, 5,000 samples, MATLAB ``val`` array (12 x N), resampled to
  100 Hz with ``scipy.signal.resample_poly(x, up=1, down=5)`` (default window).
* Every record and lead is z-scored over the 10 s window. Nothing is fitted on
  data.
* Leads are returned in the canonical order of ``configs/pipeline_v1.0.json``
  after checking the header lead names; a record whose header does not name
  the 12 canonical leads is rejected, never silently reordered.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import resample_poly

from .duplicates import MatFormatError, parse_mat, pick_signal
from .hr_check import parse_wfdb_header

CANONICAL_LEADS = ("I", "II", "III", "AVR", "AVL", "AVF", "V1", "V2", "V3", "V4", "V5", "V6")

# MAT-file v5 data types (miINT8 .. miDOUBLE)
_MI_DTYPES = {1: "i1", 2: "u1", 3: "i2", 4: "u2", 5: "i4", 6: "u4", 7: "f4", 9: "f8", 12: "i8", 13: "u8"}


class SignalError(ValueError):
    """A record that cannot be turned into a valid (12, 1000) array."""


def normalise_lead_name(name: str) -> str:
    return name.strip().upper()


def _header(hea_text: str) -> dict:
    try:
        return parse_wfdb_header(hea_text)
    except (ValueError, IndexError) as exc:
        raise SignalError(f"malformed header: {exc}") from exc


def header_lead_names(hea_text: str) -> list[str]:
    return [normalise_lead_name(s["name"]) for s in _header(hea_text)["signals"]]


def lead_permutation(names: list[str], canonical: tuple[str, ...] = CANONICAL_LEADS) -> list[int]:
    """Index of each canonical lead in ``names``; raises if any is missing or duplicated."""
    norm = [normalise_lead_name(n) for n in names]
    if len(norm) != len(canonical) or sorted(norm) != sorted(canonical):
        raise SignalError(f"header leads {norm} are not the 12 canonical leads")
    return [norm.index(c) for c in canonical]


@dataclass(frozen=True)
class RawRecord:
    fs: float
    data: np.ndarray  # (12, n) float64, canonical lead order, raw units


def read_ptbxl(hea_text: str, dat: bytes, expect_fs: float = 100.0, expect_n: int = 1000) -> RawRecord:
    h = _header(hea_text)
    if h["fs"] != expect_fs or h["n_samples"] != expect_n:
        raise SignalError(f"PTB-XL header fs={h['fs']} n={h['n_samples']}, expected {expect_fs}/{expect_n}")
    if any(s["format"] != 16 for s in h["signals"]):
        raise SignalError("only WFDB format 16 is supported")
    n = h["nsig"] * h["n_samples"]
    if len(dat) < 2 * n:
        raise SignalError("dat file shorter than header says")
    arr = np.frombuffer(dat, dtype="<i2", count=n).reshape(h["n_samples"], h["nsig"]).T.astype(np.float64)
    perm = lead_permutation([s["name"] for s in h["signals"]])
    return RawRecord(fs=h["fs"], data=arr[perm])


def read_chapman(hea_text: str, mat_bytes: bytes, expect_fs: float = 500.0, expect_n: int = 5000) -> RawRecord:
    h = _header(hea_text)
    if h["fs"] != expect_fs or h["n_samples"] != expect_n:
        raise SignalError(f"Chapman header fs={h['fs']} n={h['n_samples']}, expected {expect_fs}/{expect_n}")
    if mat_bytes[126:128] == b"MI":
        raise SignalError("big-endian MAT-file not supported")
    try:
        sig = pick_signal(parse_mat(mat_bytes))
    except MatFormatError as exc:
        raise SignalError(str(exc)) from exc
    if sig.mi_type not in _MI_DTYPES:
        raise SignalError(f"unsupported MAT data type {sig.mi_type}")
    flat = np.frombuffer(sig.data, dtype="<" + _MI_DTYPES[sig.mi_type])
    if int(np.prod(sig.dims)) != flat.size:
        raise SignalError("MAT dims do not match data length")
    arr = flat.reshape(sig.dims, order="F").astype(np.float64)
    if arr.shape == (h["n_samples"], h["nsig"]):
        arr = arr.T
    if arr.shape != (h["nsig"], h["n_samples"]):
        raise SignalError(f"unexpected signal shape {arr.shape}")
    perm = lead_permutation([s["name"] for s in h["signals"]])
    return RawRecord(fs=h["fs"], data=arr[perm])


def resample_chapman(x: np.ndarray, up: int = 1, down: int = 5) -> np.ndarray:
    """Polyphase decimation along time (axis 1), scipy default anti-alias window."""
    return resample_poly(x, up, down, axis=1)


@dataclass(frozen=True)
class Preprocessed:
    x: np.ndarray  # (12, 1000) float32
    flat_leads: int


def zscore(x: np.ndarray, eps: float = 1e-6) -> Preprocessed:
    """Per-lead z-score over the window (ddof=0). Flat leads become zeros."""
    if not np.all(np.isfinite(x)):
        raise SignalError("non-finite sample")
    mu = x.mean(axis=1, keepdims=True)
    sd = x.std(axis=1, keepdims=True)
    flat = sd[:, 0] < eps
    out = np.where(flat[:, None], 0.0, (x - mu) / np.where(flat[:, None], 1.0, sd))
    return Preprocessed(x=out.astype(np.float32), flat_leads=int(flat.sum()))


def preprocess(rec: RawRecord, target_fs: float = 100.0, target_n: int = 1000, eps: float = 1e-6) -> Preprocessed:
    x = rec.data
    if rec.fs == 500.0 and target_fs == 100.0:
        x = resample_chapman(x)
    elif rec.fs != target_fs:
        raise SignalError(f"no resampling rule from {rec.fs} Hz to {target_fs} Hz")
    if x.shape != (12, target_n):
        raise SignalError(f"shape {x.shape} after resampling, expected (12, {target_n})")
    return zscore(x, eps)
