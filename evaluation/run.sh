#!/usr/bin/env bash
# Supply an absolute directory containing test.tsv and test/*.wav from FLEURS fa_ir.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${FLEURS:?Pass an absolute path for the Persian FLEURS split}"
D="${WORKDIR:-$(mktemp -d)}"
mkdir -p "$D"
D=$(cd "$D" && pwd)
echo "Evaluation directory $D"
export OPENBLAS_NUM_THREADS=1 JOBS="${JOBS:-4}" PYTHONDONTWRITEBYTECODE=1
export ASRLIB="$D/libtinyasr.so"
rustc --edition=2024 --crate-type=cdylib --crate-name=tinyasr --cfg 'feature="std"' --cfg 'feature="c-api"' -C target-cpu=native -C opt-level=3 -C panic=abort -o "$ASRLIB" app/upstream/src/lib.rs
python3 evaluation/expand.py "$D"
python3 evaluation/prepare_ney.py "$D"
for step in stock 800 850; do
 model="$D/lite$step.tzf.gz"
 if [ "$step" = stock ];then model=app/ui/data/fa.tzf.gz;fi
 FLEURS="$FLEURS" python3 app/research/bench.py test 324 1 "$D/eval$step" "$model"
 FLEURS="$D" python3 app/research/bench.py ney 256 1 "$D/ney$step" "$model"
done
python3 evaluation/report_paired.py "$D" > "$D/metrics.json"
cat "$D/metrics.json"
