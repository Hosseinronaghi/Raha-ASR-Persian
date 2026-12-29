# Persian evaluation and limited adaptation

Raha Voice 0.3.0 ships the original Persian v2 INT4 TinyASR pack unchanged and an optional set of 159 supervised updates to its TDT joiner output biases. The adjustment is applied only in RAM to the matching SHA-256 model. The encoder, other layers, punctuation and duration head remain frozen. This is an experimental output-layer change, not full neural retraining. The original pack remains the default.

## Reproducing the study

Use a separate empty working directory with about 8 GB free. Fetch the Persian fa_ir subset of [FLEURS](https://huggingface.co/datasets/google/fleurs/tree/main/data/fa_ir) from Google, Conneau et al., 2022, CC BY 4.0. Keep its three TSVs and extract the audio archives so they sit alongside as train/, test/ and dev/. No recorded data are distributed with this package. Obtain [Vosk small Persian 0.42](https://alphacephei.com/vosk/models) separately for the comparison. No Vosk binaries or weights are shipped in the application.

Install current stable Rust (1.90 or newer recommended), Node, Python 3.12 with numpy, soundfile and vosk. The original run used Debian Rust 1.85.1 with target_feature_11, stdarch_x86_avx512 and avx512_target_feature enabled for the native reference engine. The distributed WebAssembly engine is the unmodified upstream build. Instructions for Android and Windows builds are in the parent README.

```bash
export FLEURS=/absolute/path/to/fa_ir
export VOSK_MODEL=/absolute/path/to/vosk-model-small-fa-0.42
export JOBS=4
bash research/reproduce.sh
```

Reproduction generates metrics.json and a candidate fa-adapt.js under FLEURS. Copy the candidate into ui/ only when intentionally updating the experimental model and rebuilding both apps. Hardware and implementation differences can affect token selection. Files in this folder identify the exact data split, metrics and model. These native reference tests are separate from browser smoke tests.

- Shuffle each split independently with seed 9071, then keep a single speaker recording per normalized distinct sentence. Score using the normalized transcript (fourth TSV column). No additional noise is present in the primary evaluation.
- Use 360 training recordings from positions 200–559 in that shuffled unique training set. The audio is decoded by the same stock TDT network. A single bounded, regularized correction of the joiner bias uses differences between counts of token pieces in references and predictions. The simple greedy tokenizer approximates the shipped piece vocabulary. No user audio was used.
- Validate with 140 separate development sentences. The 500-sentence evaluation combines 324 unique test sentences and 176 distinct reserved training sentences that are disjoint from our 360-sentence update set. The supplementary recordings can share speakers with training. This is a custom evaluation. Neither official FLEURS scores nor unseen speakers for every clip are implied.
- WER and CER are pooled Levenshtein rates. Normalize NFKC, Arabic yeh/kaf, digit forms, case, punctuation, joining controls and marks. CER ignores spaces. Lower is better. Test mode 1 is greedy. Mode 4 is beam search. The comparison uses the same 50 recordings for Vosk and TinyASR.
- Car profile stress test mixes synthetic 58 and 116 Hz tones at a combined 0 dB signal-to-noise ratio into 12 real clips. This isolates low-frequency suppression. It does not test real-world car noise, wind or performance across accents.
- No hardware benchmarks on Android or Windows. Direct checks on those platforms, locale-specific numbers, long sessions, noise and colloquial speech remain important before production use.
