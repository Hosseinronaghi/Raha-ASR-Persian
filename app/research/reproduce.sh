#!/bin/bash
# Native evaluation on Linux, working directory is the project root.
# See README.md first. No upload, no access to microphone.
set -euo pipefail
cd "$(dirname "$0")/.."
D="${FLEURS:?Directory containing dev.tsv, test.tsv, train.tsv and WAV subdirectories}"
: "${VOSK_MODEL:?Path to extracted vosk-model-small-fa-0.42}"
export ASRLIB="$D/libtinyasr.so" OPENBLAS_NUM_THREADS=1
rustc --edition=2024 --crate-type=cdylib --crate-name=tinyasr --cfg 'feature="std"' --cfg 'feature="c-api"' -C target-cpu=native -C opt-level=3 -C panic=abort -o "$ASRLIB" upstream/src/lib.rs
python3 research/bench.py test 324 1 "$D/base-test"
python3 research/bench.py supplement 176 1 "$D/supp"
cat "$D/base-test" "$D/supp" >"$D/ref500"
python3 research/bench.py fit 360 1 "$D/fit"
python3 research/fit.py "$D" "$D/fa-adapt.js"
python3 research/bench.py dev 140 1 "$D/dev1"
python3 research/bench.py dev 140 1 "$D/adapt-dev" "$D/adapt.gz"
python3 research/bench.py heldout 500 1 "$D/adapt-test" "$D/adapt.gz"
python3 research/bench.py heldout 500 4 "$D/precise"
head -n 50 "$D/precise" >"$D/beam4"
python3 research/vosk_eval.py "$VOSK_MODEL" "$D/vosk"
node research/render.cjs "$D/ref500" >"$D/editedFinal"
python3 research/noise.py
python3 research/report.py "$D" >"$D/metrics.json"
