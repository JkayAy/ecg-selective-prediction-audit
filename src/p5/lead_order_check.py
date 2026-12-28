"""Lead-order check (pre-registration v1.0 section 7: CHECK before first training).

Reads every header in both archives (headers only, no signal data) and counts
the distinct lead-name sequences, sampling rates and lengths. Passes only if
every record of each dataset names the 12 canonical leads; the order found is
reported and the reader (``signals.lead_permutation``) maps it to the canonical
order per record.

    PYTHONPATH=src python3 -m p5.lead_order_check --ptbxl-zip P.zip --chapman-zip C.zip --out manifests
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

from . import runlog
from .hr_check import parse_wfdb_header
from .zipio import iter_members

CANONICAL = ("I", "II", "III", "AVR", "AVL", "AVF", "V1", "V2", "V3", "V4", "V5", "V6")


def scan(zip_path: str, ptbxl: bool, limit: int | None = None) -> dict:
    orders: Counter = Counter()
    fs_n: Counter = Counter()
    bad: list[str] = []  # record names (no path) whose header lists other leads
    malformed: list[str] = []
    n = 0
    with zipfile.ZipFile(zip_path) as zf:
        for m in iter_members(zf, ".hea"):
            if ptbxl and "/records100/" not in m:
                continue
            with zf.open(m) as fh:
                text = fh.read().decode("utf-8", errors="replace")
            try:
                h = parse_wfdb_header(text)
            except (ValueError, IndexError):
                malformed.append(m)
                n += 1
                continue
            names = tuple(s["name"].strip().upper() for s in h["signals"])
            orders[" ".join(names)] += 1
            fs_n[f"{h['fs']:g} Hz x {h['n_samples']}"] += 1
            if sorted(names) != sorted(CANONICAL):
                bad.append(m)
            n += 1
            if limit and n >= limit:
                break
    all_canonical_set = not malformed and all(sorted(o.split()) == sorted(CANONICAL) for o in orders)
    return {
        "records": n,
        "lead_orders": dict(orders.most_common()),
        "fs_and_length": dict(fs_n.most_common()),
        "every_record_has_12_canonical_leads": all_canonical_set,
        "order_equals_canonical_for_all": list(orders) == [" ".join(CANONICAL)],
        "not_canonical": bad,
        "malformed_headers": malformed,
        "n_malformed_headers": len(malformed),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ptbxl-zip", required=True)
    ap.add_argument("--chapman-zip", required=True)
    ap.add_argument("--out", default="manifests")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--exceptions", nargs="*", default=[], help="record names known to fail (excluded by the readers)")
    ap.add_argument("--hash-inputs", action="store_true", help="hash the zips (slow; already hashed in runs -001 and -005)")
    a = ap.parse_args(argv)
    run = runlog.start_run("p5.lead_order_check", argv=sys.argv if argv is None else argv, seed=None,
                           input_files=[a.ptbxl_zip, a.chapman_zip], hash_inputs=a.hash_inputs)
    res = {"canonical": list(CANONICAL),
           "ptbxl_records100": scan(a.ptbxl_zip, True, a.limit),
           "chapman": scan(a.chapman_zip, False, a.limit)}
    res["pass"] = (res["ptbxl_records100"]["every_record_has_12_canonical_leads"]
                   and res["chapman"]["every_record_has_12_canonical_leads"])
    found = sorted(Path(m).stem for k in ("ptbxl_records100", "chapman")
                   for m in res[k]["not_canonical"] + res[k]["malformed_headers"])
    res["declared_exceptions"] = sorted(a.exceptions)
    res["exceptions_found"] = found
    # Pass with exceptions only if the non-canonical records are exactly the declared ones; the readers
    # reject each of them (signals.lead_permutation / malformed header), so they are excluded, not reordered.
    res["pass_with_exceptions"] = found == sorted(a.exceptions)
    res["script_sha256"] = runlog.sha256_file(Path(__file__))
    out = Path(a.out) / "lead_order_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2))
    run.finish("ok", outputs=[out])
    print(json.dumps({k: (v if k == "pass" else {kk: vv for kk, vv in v.items()} if isinstance(v, dict) else v)
                      for k, v in res.items() if k != "canonical"}, indent=1))
    return 0 if (res["pass"] or res["pass_with_exceptions"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
