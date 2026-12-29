# Persian paired evaluation

Evaluate the original Persian TinyASR pack and both quantized Lite snapshots shipped with the app. This compares the native CPU file decoder at beam 1, without user vocabulary, postprocessing or audio filters. It does not benchmark mobile latency or the full microphone pipeline.

## Reproduction

Use Linux, Rust 1.90 or later and Python 3.12 with NumPy, SoundFile, SciPy, PyArrow and huggingface-hub installed. The packaging step verifies SHA-256 on the expanded models. Allocate a few GB outside the repository.

1. Download [test.tsv](https://huggingface.co/datasets/google/fleurs/resolve/main/data/fa_ir/test.tsv) and [audio/test.tar.gz](https://huggingface.co/datasets/google/fleurs/resolve/main/data/fa_ir/audio/test.tar.gz) from Google FLEURS fa_ir. Place test.tsv and the extracted test/ directory together. The TSV SHA-256 in this run was 2f96b4df444a63964e689db45ce9445c9759b41578d010a5f758dbd29b004579.
2. From the repository root run the following command with absolute paths. The second dataset is downloaded automatically from the revision pinned in training/raha/data.py. To use a local cache place all four test parquet shards under WORKDIR/Neyshekar/data/ first.

       FLEURS=/path/to/fa_ir WORKDIR=/path/to/temporary-results JOBS=6 bash evaluation/run.sh

3. Compare metrics.json and the ordered WAV name hashes. Raw predictions and audio remain in the external working directory. The original test used rustc 1.85.1 with the stdarch_x86_avx512, avx512_target_feature and target_feature_11 compiler features enabled. The script uses modern stable Rust, so minor numeric differences are possible.

## Sampling and interpretation

- [Google FLEURS](https://huggingface.co/datasets/google/fleurs), fa_ir test. Shuffle deterministically with seed 9071 and retain one recording per alphanumeric reference key. This yields 324 distinct items from 871 rows. Some prompts appeared in previous app evaluations.
- [Neyshekar](https://huggingface.co/datasets/shekar-ai/Neyshekar), test only. Omit the first four rows used for smoke testing, check duration and signal quality, remove duplicate transcripts and PCM, shuffle with seed 850 and take 256 examples. The selected speech spans 24 speaker IDs. These are repeated observations by speaker.
- Compute corpus-level word and character edit error rates by summing distances and reference lengths before division. The primary scoring rule follows the app's Persian comparison tool. It normalizes letters and digits, strips diacritics and treats half-spaces as word boundaries. CER omits spaces. A second rule matching earlier native evaluation removes half-spaces instead. The two scores must be compared within the same rule.
- Count paired examples with fewer, more or equal word errors. For the WER change in percentage points versus stock, resample paired clips 10,000 times with seed 850 and report the 2.5th and 97.5th percentiles. These intervals measure sample variability, not variation across training runs, and do not correct for repeated speakers. They can understate uncertainty. Pretraining overlap cannot be ruled out. Keep any future model-selection data separate from a final untouched test set.
