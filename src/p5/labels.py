"""Five-class rhythm label mapping for PTB-XL and Chapman-Shaoxing/Ningbo.

The mapping lives in ``configs/label_map_v0.1.json`` (a data table, not code).
This module loads it and turns a set of source codes into a single record-level
class:

* one of the five classes (SR, SB, ST, SA, AFIB) when exactly one class is hit;
* ``'multi'`` when more than one of the five classes is hit;
* ``'none'`` when none of the five classes is hit.

Atrial flutter is NOT mapped into any class.  It is kept as a separate
``excluded_other`` flag so that it can be counted and audited.

ACRONYM TRAP (Chapman): in the Chapman condition-names file the acronym 'AF'
is atrial FLUTTER (SNOMED 164890007) and 'AFIB' is atrial FIBRILLATION
(SNOMED 164889003).  Mapping is therefore done by SNOMED code only, never by
acronym.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

DEFAULT_LABEL_MAP = Path(__file__).resolve().parents[2] / "configs" / "label_map_v0.1.json"

MULTI = "multi"
NONE = "none"


@dataclass(frozen=True)
class LabelMap:
    """Loaded label table."""

    version: str
    classes: tuple[str, ...]
    ptbxl_statement_to_class: dict[str, str]
    ptbxl_excluded_other: dict[str, str]
    chapman_snomed_to_class: dict[str, str]
    chapman_excluded_other: dict[str, str]


@dataclass(frozen=True)
class Classification:
    """Result of classifying one record."""

    label_class: str  # one of LabelMap.classes, 'multi' or 'none'
    five_class_hits: tuple[str, ...]  # distinct classes hit, in class order
    excluded_other: bool  # an excluded-other code (atrial flutter) is present


def load_label_map(path: str | Path | None = None) -> LabelMap:
    """Load and validate the label table from JSON."""
    p = Path(path) if path is not None else DEFAULT_LABEL_MAP
    with open(p, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    classes = tuple(raw["classes"])
    lm = LabelMap(
        version=str(raw["version"]),
        classes=classes,
        ptbxl_statement_to_class=dict(raw["ptbxl"]["statement_to_class"]),
        ptbxl_excluded_other=dict(raw["ptbxl"].get("excluded_other", {})),
        chapman_snomed_to_class={str(k): v for k, v in raw["chapman"]["snomed_to_class"].items()},
        chapman_excluded_other={str(k): v for k, v in raw["chapman"].get("excluded_other", {}).items()},
    )
    _validate(lm)
    return lm


def _validate(lm: LabelMap) -> None:
    """Fail loudly on an inconsistent table."""
    for name, table in (("ptbxl", lm.ptbxl_statement_to_class), ("chapman", lm.chapman_snomed_to_class)):
        bad = set(table.values()) - set(lm.classes)
        if bad:
            raise ValueError(f"{name} maps to unknown classes: {sorted(bad)}")
        if set(table.values()) != set(lm.classes):
            raise ValueError(f"{name} table does not cover every class")
    if set(lm.ptbxl_excluded_other) & set(lm.ptbxl_statement_to_class):
        raise ValueError("a PTB-XL code is both mapped and excluded")
    if set(lm.chapman_excluded_other) & set(lm.chapman_snomed_to_class):
        raise ValueError("a Chapman code is both mapped and excluded")
    if {MULTI, NONE} & set(lm.classes):
        raise ValueError("'multi' and 'none' are reserved")


def classify_codes(
    codes: Iterable[str],
    code_to_class: dict[str, str],
    excluded_other: dict[str, str],
    classes: tuple[str, ...],
) -> Classification:
    """Classify a set of codes against a code-to-class table.

    Repeated codes and several codes that map to the same class count once.
    """
    code_set = {str(c).strip() for c in codes if str(c).strip()}
    hit = {code_to_class[c] for c in code_set if c in code_to_class}
    ordered = tuple(c for c in classes if c in hit)
    flagged = any(c in excluded_other for c in code_set)
    if len(ordered) == 1:
        label = ordered[0]
    elif len(ordered) > 1:
        label = MULTI
    else:
        label = NONE
    return Classification(label, ordered, flagged)


def classify_ptbxl(scp_codes: Iterable[str], rhythm_statements: set[str], lm: LabelMap) -> tuple[Classification, int]:
    """Classify a PTB-XL record from its scp_codes keys.

    Only statements flagged as rhythm statements in scp_statements.csv are
    considered.  Returns the classification and the number of rhythm
    statements on the record (``n_rhythm_labels``), whatever their likelihood.
    """
    rhythm = [c for c in scp_codes if c in rhythm_statements]
    cls = classify_codes(rhythm, lm.ptbxl_statement_to_class, lm.ptbxl_excluded_other, lm.classes)
    return cls, len(set(rhythm))


def classify_chapman(snomed_codes: Iterable[str], lm: LabelMap) -> tuple[Classification, int]:
    """Classify a Chapman record from its '#Dx:' SNOMED codes.

    Returns the classification and ``n_rhythm_labels``: the number of distinct
    codes that are either one of the five classes or an excluded-other rhythm
    (atrial flutter).  Non-rhythm diagnoses (for example bundle branch block)
    are not counted.
    """
    codes = {str(c).strip() for c in snomed_codes if str(c).strip()}
    cls = classify_codes(codes, lm.chapman_snomed_to_class, lm.chapman_excluded_other, lm.classes)
    n_rhythm = sum(1 for c in codes if c in lm.chapman_snomed_to_class or c in lm.chapman_excluded_other)
    return cls, n_rhythm
