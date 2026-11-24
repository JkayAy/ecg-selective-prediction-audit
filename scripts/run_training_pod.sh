#!/usr/bin/env bash
# Paper 5 training on one GPU pod (pre-registration v1.0, sections 6-7). Stops at fold-9 rule fitting:
# no fold-10 or Chapman inference happens here (the loader guard refuses them before Lock 1/2).
#
#   ZIPS=/workspace/zips bash scripts/run_training_pod.sh 2>&1 | tee /workspace/train.log
set -euo pipefail
cd "$(dirname "$0")/.."
ZIPS=${ZIPS:-/workspace/zips}
PTB="$ZIPS/ptb-xl-1.0.3.zip"
CHAP="$ZIPS/ecg-arrhythmia-1.0.0.zip"
export PYTHONPATH=src

echo "== $(date -u +%FT%TZ) verify zips against the hashes recorded in runs P5-20261121-*"
echo "2d98687a9c69c8df03dbd69e0c569b3363981a0f667861c279c747d4aec29812  $PTB" | sha256sum -c -
echo "2e4c5f2e89153c1acd2e418d4dec9a6b59881167ac07156061ccafadf5fce1d3  $CHAP" | sha256sum -c -

echo "== $(date -u +%FT%TZ) unit tests"
python3 tests/run_tests.py | tail -1

echo "== $(date -u +%FT%TZ) build arrays (all splits; held-out arrays stay locked by the loader guard)"
python3 -m p5.build_arrays --ptbxl-zip "$PTB" --chapman-zip "$CHAP" \
  --splits ptbxl_train ptbxl_tune ptbxl_rulefit ptbxl_test chapman

echo "== $(date -u +%FT%TZ) hyperparameter search (20 configs, seed 1000)"
python3 -m p5.train search --device cuda
SEARCH=$(ls -d runs/P5-* | while read d; do grep -q '"script": "p5.train.search"' "$d/run.json" && echo "$d"; done | tail -1)
echo "search run: $SEARCH"

for SET in A B; do
  echo "== $(date -u +%FT%TZ) ensemble $SET"
  python3 -m p5.train ensemble --set "$SET" --search-run "$SEARCH" --device cuda
  ENS=$(ls -d runs/P5-* | while read d; do grep -q '"script": "p5.train.ensemble"' "$d/run.json" && echo "$d"; done | tail -1)
  echo "ensemble $SET run: $ENS"
  echo "== $(date -u +%FT%TZ) rules on fold 9 for ensemble $SET"
  python3 -m p5.rules --scores "$ENS/predictions/fold9_scores.csv"
done
echo "== $(date -u +%FT%TZ) done"
