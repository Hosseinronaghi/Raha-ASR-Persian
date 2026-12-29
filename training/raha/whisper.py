"""Multilingual Whisper LoRA with on-device CT2 int8 exports."""

import tempfile
import soundfile as sf
from .data import asset

FILES = "added_tokens.json config.json generation_config.json merges.txt model.safetensors normalizer.json preprocessor_config.json special_tokens_map.json tokenizer.json tokenizer_config.json vocab.json".split()


def convert(source, out):
    from ctranslate2.converters import TransformersConverter

    converter = TransformersConverter(
        str(source), copy_files=["tokenizer.json", "preprocessor_config.json"]
    )
    converter.convert(str(out), quantization="int8", force=True)
    if not (out / "model.bin").is_file():
        raise RuntimeError("CT2 export failed")


class Whisper:
    def __init__(self, cache, device, model):
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        from peft import LoraConfig, get_peft_model

        tag = {"base": "whisper-base", "small": "whisper-small"}[model]
        for f in FILES:
            asset(cache, tag, f)
        self.base = cache / tag
        self.device = device
        self.proc = WhisperProcessor.from_pretrained(
            self.base, language="persian", task="transcribe", local_files_only=True
        )
        net = WhisperForConditionalGeneration.from_pretrained(
            self.base, local_files_only=True
        )
        net.config.use_cache = False
        net.generation_config.forced_decoder_ids = None
        net.config.forced_decoder_ids = None
        net.config.suppress_tokens = None
        net.config.begin_suppress_tokens = None
        net.config.max_length = 20
        self.start = net.config.decoder_start_token_id
        net.gradient_checkpointing_enable(
            gradient_checkpointing_kwargs={"use_reentrant": False}
        )
        self.net = get_peft_model(
            net,
            LoraConfig(
                r=8 if model == "base" else 16,
                lora_alpha=16 if model == "base" else 32,
                target_modules=["q_proj", "v_proj"],
                lora_dropout=0.05,
                bias="none",
            ),
        )
        self.net.to(device)

    def loss(self, rows):
        audio = [sf.read(p, dtype="float32")[0] for p, _ in rows]
        x = self.proc.feature_extractor(
            audio, sampling_rate=16000, return_tensors="pt"
        ).input_features
        y = self.proc.tokenizer(
            [s for _, s in rows],
            padding=True,
            return_tensors="pt",
            truncation=True,
            max_length=448,
        )
        labels = y.input_ids.masked_fill(y.attention_mask.ne(1), -100)
        if not (labels[:, 0] == self.start).all():
            raise ValueError("Unexpected Whisper prefix")
        return self.net(
            input_features=x.to(self.device), labels=labels[:, 1:].to(self.device)
        ).loss

    def export(self, path, adapter):
        self.net.save_pretrained(str(adapter), save_embedding_layers=False)
        net = self.net.merge_and_unload(safe_merge=True).cpu().float().eval()
        net.config.use_cache = True
        with tempfile.TemporaryDirectory(dir=self.base.parent) as tmp:
            net.save_pretrained(tmp, safe_serialization=True)
            self.proc.save_pretrained(tmp)
            del net, self.net
            import gc

            gc.collect()
            convert(tmp, path)

    def predict(self, path, rows):
        from faster_whisper import WhisperModel

        m = WhisperModel(
            str(path),
            device="cpu",
            compute_type="int8",
            cpu_threads=3,
            local_files_only=True,
        )
        out = []
        for p, _ in rows:
            s, _ = m.transcribe(
                sf.read(p, dtype="float32")[0],
                language="fa",
                task="transcribe",
                beam_size=1,
                temperature=0,
                condition_on_previous_text=False,
                vad_filter=False,
            )
            out.append("".join(z.text for z in s).strip())
        return out
