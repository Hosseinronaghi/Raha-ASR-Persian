"""Raha Lite. Train the vocabulary projection against all TDT alignments on frozen native features."""

import ctypes as C, gzip, hashlib, os, struct, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from .offline import Tiny, join
from .data import asset
from .tdt_loss import tdt_loss


def build(cache):
    lib = cache / "libtinyasr.so"
    if not lib.exists():
        src = Path(__file__).resolve().parents[1] / "native/src/lib.rs"
        subprocess.run(
            [
                "rustc",
                "--edition=2024",
                "--crate-type=cdylib",
                "--crate-name=tinyasr",
                "--cfg",
                'feature="std"',
                "--cfg",
                'feature="c-api"',
                "-C",
                "target-cpu=native",
                "-C",
                "opt-level=3",
                "-C",
                "panic=abort",
                "-o",
                str(lib),
                str(src),
            ],
            check=True,
        )
    return lib


class Lite:
    def __init__(self, cache, device):
        self.device = device
        self.lib = build(cache)
        self.base = asset(cache, "TinyASR", "models/fa.tzf.gz")
        self.vad = asset(cache, "TinyASR", "models/silero_vad.onnx.gz")
        tok = asset(
            cache,
            "TinyASR",
            "checkpoints/float32/fa/tokenizer/fa/tokenizer.model",
            "tokenizer/fa/tokenizer.model",
        )
        self.raw = gzip.decompress(self.base.read_bytes())
        for b, digest in [
            (
                self.raw,
                "a80a02ad9ebf8d07b44ab748f7117a76406dab060b4db24d919095e4aab18d8e",
            ),
            (
                tok.read_bytes(),
                "de15ce4a8e752eac752830d9f12ad05673940ac4471e942a6bc528416d521fbd",
            ),
            (
                self.vad.read_bytes(),
                "4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13",
            ),
        ]:
            if hashlib.sha256(b).hexdigest() != digest:
                raise ValueError("Unexpected TinyASR resource")
        os.environ.update(
            V5_LANGS="fa", V5_TOK_SIZE="1024", V5_OWN_PIECES="fa", V5_BPE_DROPOUT="0"
        )
        from .v5tok import Tokenizer

        self.tok = Tokenizer(str(tok.parents[1]))
        x = self.raw
        idx = x.rindex(struct.pack("<I", 1056) + b"\x05\0<blk>") + 4
        for s in self.tok.pieces:
            n = struct.unpack_from("<H", x, idx)[0]
            idx += 2
            if x[idx : idx + n].decode() != s:
                raise ValueError("Model and tokenizer disagree")
            idx += n

        def offset(k, shape, quant=False):
            name = ("joiner." + k).encode()
            i = x.index(name) + len(name)
            header = struct.pack(
                "<BB" + "I" * len(shape), int(quant), len(shape), *shape
            )
            if quant:
                header += struct.pack("<BIB", 8, 512, 1)
            if not x.startswith(header, i):
                raise ValueError(k)
            return (i + len(header) + 3) & ~3

        self.w = offset("output_linear.weight", (1056, 512), True)
        self.s = self.w + 1056 * 512
        self.b = offset("output_linear.bias", (1056,))
        w = np.frombuffer(x, "i1", 1056 * 512, self.w).reshape(1056, 512).astype("f")
        scale = np.frombuffer(x, "<f2", 1056, self.s).astype("f")[:, None]
        self.net = torch.nn.Linear(512, 1056)

        def vec(i, n):
            return torch.from_numpy(np.frombuffer(x, "<f4", n, i).copy())

        with torch.no_grad():
            self.net.weight.copy_(torch.from_numpy(w * scale))
            self.net.bias.copy_(vec(self.b, 1056))
        self.net.to(device)
        self.dw = (
            vec(offset("duration_linear.weight", (5, 512)), 5 * 512)
            .view(5, 512)
            .to(device)
        )
        self.db = vec(offset("duration_linear.bias", (5,)), 5).to(device)
        self.runtime = Tiny(self.lib, self.base, self.vad)
        self.fn = self.runtime.lib.raha_features
        P, Z = C.c_void_p, C.c_size_t
        self.fn.argtypes = [P, P, Z, P, Z, P, Z, P]
        self.fn.restype = Z

    def loss(self, rows):
        p, text = rows[0]
        x, sr = sf.read(p, dtype="float32")
        ids = self.tok.encode(text.replace('"', "").strip(), "fa")
        ids = [i for i in ids if i > 2]
        if not ids or len(ids) > 350:
            raise ValueError("Unsupported Lite label: " + str(p))
        y = np.array(ids, dtype=np.uint32)
        e = np.empty((800, 512), "f")
        d = np.empty((len(ids) + 1, 512), "f")
        t = self.fn(
            self.runtime.m,
            x.ctypes.data,
            len(x),
            y.ctypes.data,
            len(y),
            e.ctypes.data,
            e.size,
            d.ctypes.data,
        )
        if not t:
            raise RuntimeError("Native features failed: " + str(p))
        a = torch.from_numpy(e[:t]).to(self.device)
        b = torch.from_numpy(d).to(self.device)
        z = torch.tanh(a[:, None] + b[None])
        logits = self.net(z)
        dur = torch.nn.functional.linear(z, self.dw, self.db)
        tensor = lambda v: torch.tensor([v], device=self.device, dtype=torch.long)
        return tdt_loss(
            logits[None],
            dur[None],
            tensor(ids),
            tensor(t),
            tensor(len(ids)),
            0,
            range(5),
        ).mean() / len(ids)

    def serialize(self):
        x = bytearray(self.raw)
        w = self.net.weight.detach().cpu().numpy()
        scale = np.maximum(np.max(abs(w), axis=1) / 127, 1e-7).astype("<f2")
        q = np.clip(np.rint(w / scale[:, None]), -127, 127).astype("i1")
        for i, arr in [
            (self.w, q),
            (self.s, scale),
            (self.b, self.net.bias.detach().cpu().numpy().astype("<f4")),
        ]:
            x[i : i + arr.nbytes] = arr.tobytes()
        return x

    def export(self, path):
        import shutil

        path.mkdir(exist_ok=True, parents=True)
        (path / "fa.tzf.gz").write_bytes(
            gzip.compress(self.serialize(), compresslevel=3, mtime=0)
        )
        shutil.copyfile(self.vad, path / "silero_vad.onnx.gz")

    def predict(self, path, rows):
        m = Tiny(self.lib, path / "fa.tzf.gz", self.vad)
        try:
            return [join(m.run(p)[0]) for p, _ in rows]
        finally:
            m.close()
