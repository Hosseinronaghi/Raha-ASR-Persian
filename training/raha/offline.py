"""Raha offline ASR. Pure stdlib for TinyASR, optional local-only faster-whisper."""

import argparse, array, ctypes as C, gzip, json, os, subprocess, time, wave, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def pcm(path):
    try:
        f = wave.open(str(path), "rb")
    except (wave.Error, EOFError):
        f = None
    if f:
        with f:
            if (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, 16000):
                while b := f.readframes(64000):
                    yield array.array(
                        "f", (i / 32768 for i in array.array("h", b))
                    ).tobytes()
                return
    exe = HERE / "ffmpeg.exe"
    if not exe.is_file():
        exe = shutil.which("ffmpeg")
    if exe:
        cmd = [
            str(exe),
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path.resolve()),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "-",
        ]
    elif os.name == "nt" and (HERE / "decode.exe").is_file():
        cmd = [str(HERE / "decode.exe"), str(path.resolve())]
    else:
        raise RuntimeError("Install FFmpeg or supply a 16 kHz mono PCM16 WAV.")
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as p:
        while b := p.stdout.read(256000):
            yield b
        if p.wait():
            raise RuntimeError(
                "Cannot decode audio. Add FFmpeg or use 16 kHz mono PCM16 WAV."
            )


def read(p):
    return gzip.open(p, "rb").read() if p.suffix == ".gz" else p.read_bytes()


def join(words):
    return "".join(("" if w.get("join") else " ") + w["text"] for w in words).strip()


class Tiny:
    def __init__(self, lib, model, vad, threads=2):
        self.lib = lib = C.CDLL(str(Path(lib).resolve()))
        P, Z, U, S = C.c_void_p, C.c_size_t, C.c_uint32, C.c_char_p

        def api(name, result, *args):
            fn = getattr(lib, "tinyasr_" + name)
            fn.argtypes = args
            fn.restype = result
            return fn

        self.err = e = C.create_string_buffer(1024)
        a, v = read(Path(model)), read(Path(vad))
        self.m = api("load", P, P, Z, P, Z, P, Z)(a, len(a), v, len(v), e, 1024)
        if not self.m:
            raise ValueError(e.value)
        api("set_threads", None, P, U)(self.m, threads)
        self.new = api("file_new", P, P, S, U, P, Z)
        self.push = api("file_push", None, P, P, Z)
        self.finish = api("file_finish", None, P)
        self.next = api("file_next", S, P)
        self.release = api("file_free", None, P)
        self.free = api("free", None, P)

    def close(self):
        if self.m:
            self.free(self.m)
            self.m = None

    def run(self, path, beam=1, progress=False):
        f = self.new(self.m, b"fa", beam, self.err, 1024)
        if not f:
            raise ValueError(self.err.value)
        words = []

        def drain():
            while b := self.next(f):
                words.extend(json.loads(b))

        n = 0
        try:
            for piece in pcm(Path(path)):
                self.push(f, piece, len(piece) // 4)
                drain()
                n += len(piece) // 4
                if progress and n % 4800000 == 0:
                    print("Audio minutes:", n // 960000, flush=True)
            self.finish(f)
            drain()
        finally:
            self.release(f)
        return words, n / 16000


def captions(words):
    line = []
    for w in words:
        if (
            line
            and not w.get("join")
            and (
                w["start"] - line[-1]["end"] > 0.8
                or w["end"] - line[0]["start"] > 6
                or len(join(line + [w])) > 72
            )
        ):
            yield line
            line = []
        line.append(w)
    if line:
        yield line


def stamp(s, sep):
    m, ms = divmod(max(0, round(s * 1000)), 1000)
    h, m = divmod(m, 3600)
    return f"{h:02}:{m // 60:02}:{m % 60:02}{sep}{ms:03}"


def save(stem, words, meta):
    cues = list(captions(words))
    outputs = {
        "txt": "\n".join(map(join, cues)) + "\n",
        "json": json.dumps(
            dict(meta, words=words, text=join(words)), ensure_ascii=False, indent=2
        ),
    }
    for ext, sep in [("srt", ","), ("vtt", ".")]:
        out = "WEBVTT\n\n" if ext == "vtt" else ""
        for i, c in enumerate(cues, 1):
            a = c[0]["start"]
            b = max(a + 0.01, c[-1]["end"])
            out += f"{i}\n{stamp(a, sep)} --> {stamp(b, sep)}\n{join(c)}\n\n"
        outputs[ext] = out
    for ext, value in outputs.items():
        Path(str(stem) + "." + ext).write_text(value, encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--threads", type=int, default=2, choices=range(1, 33))
    p.add_argument("--beam", type=int, default=1, choices=[1, 2, 4])
    p.add_argument(
        "--lib",
        type=Path,
        default=HERE / ("tinyasr.dll" if os.name == "nt" else "libtinyasr.so"),
    )
    p.add_argument("--model", type=Path, default=HERE / "models/fa.tzf.gz")
    p.add_argument("--vad", type=Path, default=HERE / "models/silero_vad.onnx.gz")
    p.add_argument("--whisper", type=Path, help="local CT2 model directory")
    p.add_argument("--cuda", action="store_true")
    p.add_argument("--batch", type=int, default=1, choices=[1, 2, 4, 8, 16])
    args = p.parse_args()
    if not args.input.is_file():
        p.error("Missing input")
    start = time.perf_counter()
    if args.whisper:
        os.environ["HF_HUB_OFFLINE"] = "1"
        from faster_whisper import WhisperModel, BatchedInferencePipeline

        model = WhisperModel(
            str(args.whisper.resolve()),
            device="cuda" if args.cuda else "cpu",
            compute_type="int8_float16" if args.cuda else "int8",
            cpu_threads=args.threads,
            local_files_only=True,
        )
        kw = {}
        if args.batch > 1:
            model = BatchedInferencePipeline(model=model)
            kw["batch_size"] = args.batch
        segments, info = model.transcribe(
            str(args.input),
            language="fa",
            task="transcribe",
            vad_filter=True,
            beam_size=args.beam,
            word_timestamps=True,
            condition_on_previous_text=False,
            **kw,
        )
        words = [
            dict(
                start=w.start,
                end=w.end,
                text=w.word.strip(),
                join=not w.word.startswith(" "),
            )
            for s in segments
            for w in s.words or []
        ]
        duration = info.duration
    else:
        model = Tiny(args.lib, args.model, args.vad, args.threads)
        try:
            words, duration = model.run(args.input, args.beam, True)
        finally:
            model.close()
    if not duration:
        raise ValueError("Empty recording")
    elapsed = time.perf_counter() - start
    info = dict(
        model=(args.whisper or args.model).name,
        beam=args.beam,
        threads=args.threads,
        audio_s=duration,
        elapsed_s=round(elapsed, 3),
        rtf=round(elapsed / duration, 5),
        speed_x=round(duration / elapsed, 2),
        words_count=len(words),
    )
    stem = args.out or args.input.with_name(args.input.stem + ".raha")
    stem.parent.mkdir(parents=True, exist_ok=True)
    save(stem, words, info)
    print(json.dumps(info))


if __name__ == "__main__":
    main()
