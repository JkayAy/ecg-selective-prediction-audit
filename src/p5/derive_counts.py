"""Derive closed-set and dedup-adjusted counts from the audit manifests (deterministic, no raw data).

Writes manifests/closed_set_counts.json.  Input hashes are recorded so the figures trace to the
manifests produced by runs -001 (PTB-XL), -004 (Chapman headers) and -005 (Chapman duplicates).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

CLASSES = ["SR", "SB", "ST", "SA", "AFIB"]


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def derive(manifests: Path) -> dict:
    pt = list(csv.DictReader(open(manifests / "ptbxl_manifest.csv")))
    ch = list(csv.DictReader(open(manifests / "chapman_manifest.csv")))
    dup = {r["record_id"] for r in csv.DictReader(open(manifests / "chapman_duplicates.csv"))}
    out: dict = {"inputs_sha256": {n: _sha(manifests / n) for n in
                 ["ptbxl_manifest.csv", "chapman_manifest.csv", "chapman_duplicates.csv"]}}

    def block(rows, dedup_ids=frozenset(), idkey="record_id"):
        rows = [r for r in rows if r[idkey] not in dedup_ids]
        c = Counter(r["label_class"] for r in rows)
        single = {k: c.get(k, 0) for k in CLASSES}
        n_single = sum(single.values())
        n = len(rows)
        return {"n_records": n, "single_class_counts": single, "n_single_class": n_single,
                "n_multi": c.get("multi", 0), "n_none": c.get("none", 0),
                "prevalence_among_single_class": {k: round(v / n_single, 4) for k, v in single.items()},
                "fraction_not_single_class": round((n - n_single) / n, 4)}

    out["ptbxl_all"] = block(pt, idkey="ecg_id")
    for sp in ("train", "tune", "rulefit", "test"):
        out[f"ptbxl_{sp}"] = block([r for r in pt if r["split"] == sp], idkey="ecg_id")
    out["chapman_no_dedup"] = block(ch)
    out["chapman_dedup"] = block(ch, dup)
    out["note"] = "multi-class pair counts: see chapman_summary.json (pairs double-count records with 3 classes)"
    # none split into flutter-coded and other
    nf = Counter()
    for r in ch:
        if r["record_id"] in dup or r["label_class"] != "none":
            continue
        nf["none_flutter_coded" if r["excluded_other"] in ("1", "True", "true") else "none_other"] += 1
    out["chapman_dedup_none_breakdown"] = dict(nf)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifests", default="manifests")
    a = ap.parse_args()
    m = Path(a.manifests)
    res = derive(m)
    (m / "closed_set_counts.json").write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: res[k] for k in ("chapman_dedup", "ptbxl_all", "chapman_dedup_none_breakdown")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
