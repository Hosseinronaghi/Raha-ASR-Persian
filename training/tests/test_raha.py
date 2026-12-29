import tempfile, unittest, json
from pathlib import Path
import numpy as np
import soundfile as sf
from raha.data import normalized, metrics, prepare
from raha.offline import save, stamp, join


class Raha(unittest.TestCase):
    def test_text(self):
        self.assertEqual(normalized("كِتاب 23، يک"), "کتاب ۲۳ یک")
        self.assertEqual(metrics(["می‌روم"], ["می روم"])["wer_pct"], 0)
        self.assertEqual(metrics(["سلام رها"], ["سلام"])["wer_pct"], 50)
        self.assertEqual(metrics(["سلام"], [""])["cer_pct"], 100)

    def test_time(self):
        self.assertEqual(stamp(3599.9999, ","), "01:00:00,000")
        w = [
            dict(text="سلام", start=0, end=0.6),
            dict(text="!", join=True, start=0.6, end=0.7),
        ]
        self.assertEqual(join(w), "سلام!")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x"
            save(p, w, {})
            self.assertIn("00:00:00,700", p.with_suffix(".srt").read_text())
            self.assertTrue(p.with_suffix(".vtt").read_text().startswith("WEBVTT"))
            self.assertEqual(
                json.loads(p.with_suffix(".json").read_text())["text"], "سلام!"
            )

    def test_custom(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for i, s in enumerate(["train", "validation", "test"]):
                sf.write(p / (s + ".wav"), np.sin(np.arange(8000) * (i + 1) / 8), 8000)
                (p / (s + ".jsonl")).write_text(
                    json.dumps(dict(audio=s + ".wav", text="رها", speaker_id=i))
                )
            data, _ = prepare(p, "smoke", p)
            self.assertEqual(sf.info(data["train"][0][0]).samplerate, 16000)
            (p / "test.jsonl").write_text((p / "train.jsonl").read_text())
            with self.assertRaisesRegex(ValueError, "Speaker"):
                prepare(p, "smoke", p)

    def test_resume(self):
        import torch
        from raha.train import resume

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            torch.save(dict(signature="a", step=1), d / "step-01.pt")
            (d / "step-02.pt").write_bytes(b"incomplete")
            self.assertEqual(resume(d, "a")["step"], 1)
            with self.assertRaises(ValueError):
                resume(d, "b")


if __name__ == "__main__":
    unittest.main()
