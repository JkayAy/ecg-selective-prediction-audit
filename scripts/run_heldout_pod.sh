#!/usr/bin/env bash
# Held-out phases (pre-registration section 9). Each phase refuses to run unless its lock verifies,
# including that the author's pushed tag contains the locked commit (fetch tags first).
#
#   bash scripts/run_heldout_pod.sh fold10    # after lock 1 + tag p5-lock1
#   bash scripts/run_heldout_pod.sh chapman   # after lock 2 + tag p5-lock2
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
PHASE=$1
latest() { ls -d runs/P5-* | while read d; do grep -q "\"script\": \"$1\"" "$d/run.json" && grep -q "$2" "$d/run.json" && echo "$d"; done | tail -1; }
ENS_A=${ENS_A:?set ENS_A to the ensemble A run}
ENS_B=${ENS_B:?set ENS_B to the ensemble B run}
case "$PHASE" in
  fold10)
    for E in "$ENS_A" "$ENS_B" ${ENS_VARIANTS:-}; do
      echo "== $(date -u +%FT%TZ) fold-10 inference for $E"
      python3 -m p5.confirm infer --ensemble-run "$E" --split ptbxl_test
    done ;;
  chapman)
    for E in "$ENS_A" "$ENS_B" ${ENS_VARIANTS:-}; do
      for S in chapman chapman_other; do
        echo "== $(date -u +%FT%TZ) $S inference for $E"
        python3 -m p5.confirm infer --ensemble-run "$E" --split "$S"
      done
    done ;;
  *) echo "phase is fold10 or chapman"; exit 2 ;;
esac
echo "== $(date -u +%FT%TZ) done"
