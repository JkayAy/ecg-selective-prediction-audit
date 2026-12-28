#!/usr/bin/env bash
# Section-10 training variants (configs/sensitivity_v1.0.json) and the chapman_other array.
# Run after scripts/run_training_pod.sh. No held-out inference happens here.
#
#   ZIPS=/workspace/zips bash scripts/run_variants_pod.sh 2>&1 | tee /workspace/variants.log
set -euo pipefail
cd "$(dirname "$0")/.."
ZIPS=${ZIPS:-/workspace/zips}
PTB="$ZIPS/ptb-xl-1.0.3.zip"
CHAP="$ZIPS/ecg-arrhythmia-1.0.0.zip"
export PYTHONPATH=src

latest() { ls -d runs/P5-* | while read d; do grep -q "\"script\": \"$1\"" "$d/run.json" && echo "$d"; done | tail -1; }

echo "== $(date -u +%FT%TZ) unit tests"
python3 tests/run_tests.py | tail -1
echo "== $(date -u +%FT%TZ) build chapman_other"
python3 -m p5.build_arrays --chapman-zip "$CHAP" --splits chapman_other

for V in classweighted validated; do
  echo "== $(date -u +%FT%TZ) variant $V: search"
  python3 -m p5.train search --variant "$V" --ptbxl-zip "$PTB" --device cuda
  S=$(latest p5.train.search); echo "search run: $S"
  echo "== $(date -u +%FT%TZ) variant $V: ensemble (seeds 0-4)"
  python3 -m p5.train ensemble --set A --variant "$V" --search-run "$S" --ptbxl-zip "$PTB" --device cuda
  E=$(latest p5.train.ensemble); echo "ensemble run: $E"
  python3 -m p5.rules --scores "$E/predictions/fold9_scores.csv"
done
echo "== $(date -u +%FT%TZ) done"
