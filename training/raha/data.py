"""Pinned downloads, reproducible subsets, optional private Persian recordings."""

import hashlib, io, json, math, re, unicodedata
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

REVS = {
    "TinyASR": (
        "TelegramMessenger/TinyASR",
        "7a22af6ecb5b28aab96afb92be6b528b079a4d7d",
    ),
    "whisper-base": ("openai/whisper-base", "e37978b90ca9030d5170a5c07aadb050351a65bb"),
    "whisper-small": (
        "openai/whisper-small",
        "973afd24965f72e36ca33b3055d56a652f456b4d",
    ),
    "Neyshekar": ("shekar-ai/Neyshekar", "781130530b8e229699122d4eba89721d1e5e521a"),
}
SIZES = {"smoke": (8, 3, 4), "pilot": (512, 32, 64), "full": (None, None, None)}
SPLITS = ("train", "validation", "test")


def asset(cache, tag, name, dest=None):
    path = cache / tag / (dest or name)
    if not path.is_file():
        from huggingface_hub import hf_hub_download
        import shutil

        path.parent.mkdir(parents=True, exist_ok=True)
        repo, rev = REVS[tag]
        print("Downloading", tag, name, flush=True)
        src = hf_hub_download(
            repo,
            name,
            revision=rev,
            repo_type="dataset" if tag == "Neyshekar" else "model",
            local_dir=cache / tag,
        )
        if Path(src).resolve() != path.resolve():
            shutil.copyfile(src, path)
    return path


def normalized(s):
    s = (
        unicodedata.normalize("NFKC", s)
        .lower()
        .translate(str.maketrans("يىك٠١٢٣٤٥٦٧٨٩0123456789", "ییک۰۱۲۳۴۵۶۷۸۹۰۱۲۳۴۵۶۷۸۹"))
    )
    s = re.sub("[ـ\u064b-\u065f\u0670]", "", s)
    return " ".join(re.sub(r"[^\w]+|_", " ", s).split())


def source(cache, split, custom):
    if custom:
        with (custom / (split + ".jsonl")).open(encoding="utf-8-sig") as f:
            for line in f:
                if not line.strip():
                    continue
                v = json.loads(line)
                yield (custom / v["audio"]).resolve(), v["text"], v["speaker_id"]
    else:
        import pyarrow.parquet as pq

        count = 22 if split == "train" else 4
        for i in range(count):
            p = asset(
                cache, "Neyshekar", f"data/{split}-{i:05d}-of-{count:05d}.parquet"
            )
            for b in pq.ParquetFile(p).iter_batches(
                batch_size=16, columns=["audio", "text", "speaker_id"]
            ):
                for v in b.to_pylist():
                    yield io.BytesIO(v["audio"]["bytes"]), v["text"], v["speaker_id"]


def prepare(cache, mode, custom=None):
    sets = {}
    speakers = {}
    seen = set()
    signature = hashlib.sha256()
    wav = cache / "wav"
    wav.mkdir(exist_ok=True, parents=True)
    for split, limit in zip(SPLITS, SIZES[mode]):
        rows = []
        skipped = 0
        duration = 0
        for src, text, speaker in source(cache, split, custom):
            text = " ".join(
                unicodedata.normalize("NFC", text)
                .translate(str.maketrans("يك", "یک"))
                .split()
            )
            if speaker is None or not str(speaker).strip():
                raise ValueError("Missing speaker_id")
            speaker = str(speaker)
            if speakers.setdefault(speaker, split) != split:
                raise ValueError("Speaker overlaps splits: " + speaker)
            with sf.SoundFile(src) as f:
                if (
                    not (0.6 <= len(f) / f.samplerate <= 25)
                    or not normalized(text)
                    or len(text) > 340
                ):
                    skipped += 1
                    continue
                x = f.read(dtype="float32", always_2d=True).mean(axis=1)
                sr = f.samplerate
            if sr != 16000:
                g = math.gcd(sr, 16000)
                x = resample_poly(x, 16000 // g, sr // g)
            if not np.isfinite(x).all() or np.max(np.abs(x)) < 1e-4:
                skipped += 1
                continue
            x = np.clip(x * 32768, -32768, 32767).astype("<i2")
            key = hashlib.sha256(x.tobytes()).hexdigest()
            if key in seen:
                skipped += 1
                continue
            seen.add(key)
            p = wav / (key + ".wav")
            if not p.is_file():
                tmp = p.with_suffix(".tmp.wav")
                sf.write(tmp, x, 16000, subtype="PCM_16")
                tmp.replace(p)
            signature.update(json.dumps([split, key, text, speaker]).encode())
            rows.append((p, text))
            duration += len(x) / 16000
            if limit and len(rows) >= limit:
                break
        if not rows:
            raise ValueError("Empty split: " + split)
        sets[split] = rows
        print(
            split,
            len(rows),
            "hours",
            round(duration / 3600, 4),
            "filtered",
            skipped,
            flush=True,
        )
    return sets, signature.hexdigest()


def metrics(refs, hyps):
    from rapidfuzz.distance.Levenshtein import distance

    if not refs or len(refs) != len(hyps):
        raise ValueError("Missing paired predictions")
    w = c = n = m = 0
    for a, b in zip(refs, hyps):
        a, b = normalized(a), normalized(b)
        w += distance(a.split(), b.split())
        n += len(a.split())
        a, b = a.replace(" ", ""), b.replace(" ", "")
        c += distance(a, b)
        m += len(a)
    return dict(
        n=len(refs),
        wer_pct=round(100 * w / max(n, 1), 3),
        cer_pct=round(100 * c / max(m, 1), 3),
    )
