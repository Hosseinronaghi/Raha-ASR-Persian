"""Single GPU training with rotating checkpoints and paired offline evaluation."""

import argparse, hashlib, json, math, os, random, shutil, tempfile, time, gc
from pathlib import Path

os.environ.update(
    USE_TF="0",
    USE_FLAX="0",
    TOKENIZERS_PARALLELISM="false",
    HF_HUB_DISABLE_TELEMETRY="1",
)
import torch
from .data import prepare, metrics, SIZES, REVS


def atomic(path, writer):
    tmp = path.with_name(path.name + ".part")
    writer(tmp)
    os.replace(tmp, path)


def dump(path, data):
    atomic(
        path,
        lambda p: p.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
        ),
    )


def restore(params, weights):
    if params.keys() != weights.keys():
        raise ValueError("Checkpoint parameters mismatch")
    with torch.no_grad():
        for k, p in params.items():
            p.copy_(weights[k])


def snapshots(out):
    return sorted(out.glob("step-*.pt"), reverse=True)


def resume(out, signature):
    files = snapshots(out)
    for path in files:
        try:
            state = torch.load(path, map_location="cpu", weights_only=True)
        except Exception as exc:
            print("Unreadable checkpoint", path, exc, flush=True)
            continue
        if state["signature"] != signature:
            raise ValueError("Data or settings changed. Choose a new run ID.")
        return state
    if files:
        raise RuntimeError(
            "No valid checkpoint. Keep this folder and use a new run ID."
        )
    return None


def train(m, a, sets, out, signature, device):
    lite = a.model == "lite"
    gpu = device == "cuda"
    cap = torch.cuda.get_device_properties(0).total_memory / 2**30 if gpu else 0
    batch = (
        1
        if lite or a.mode == "smoke"
        else (a.batch or (4 if cap >= 20 else 2 if cap >= 11 else 1))
    )
    effective = 1 if a.mode == "smoke" else (4 if lite else 8)
    rows = sets["train"]
    per_epoch = math.ceil(len(rows) / effective)
    total = per_epoch * a.epochs if a.mode != "smoke" else 2
    params = {k: p for k, p in m.net.named_parameters() if p.requires_grad}
    if gpu and not all(p.is_cuda for p in params.values()):
        raise RuntimeError("Parameters are not on GPU")
    lr = {"lite": 4e-5, "base": 1e-4, "small": 7e-5}[a.model]
    optimizer = torch.optim.AdamW(list(params.values()), lr=lr, weight_decay=0.01)
    fp16 = gpu and not lite and not torch.cuda.is_bf16_supported()
    scaler = torch.amp.GradScaler("cuda", enabled=fp16, init_scale=128.0)
    start = 0
    best = float("inf")
    best_step = 0
    best_weights = None
    state = resume(out, signature)
    if state:
        restore(params, state["model"])
        optimizer.load_state_dict(state["optimizer"])
        if fp16 and state["scaler"]:
            scaler.load_state_dict(state["scaler"])
        start = state["step"]
        best = state["best"]
        best_weights = state["best_weights"]
        best_step = state["best_step"]
        del state
    print(
        "Trainable parameters",
        sum(p.numel() for p in params.values()),
        "batch",
        batch,
        "effective",
        effective,
        "resume",
        start,
        "target",
        total,
        flush=True,
    )

    def weights():
        return {k: p.detach().cpu().clone() for k, p in params.items()}

    def loss(group):
        with torch.autocast(
            "cuda",
            enabled=gpu and not lite,
            dtype=torch.float16 if fp16 else torch.bfloat16,
        ):
            return m.loss(group)

    def save(step):
        payload = dict(
            signature=signature,
            model=weights(),
            device=device,
            gpu=torch.cuda.get_device_name(0) if gpu else None,
            peak_MiB=round(torch.cuda.max_memory_allocated()/2**20,1) if gpu else 0,
            optimizer=optimizer.state_dict(),
            scaler=scaler.state_dict(),
            step=step,
            best=best,
            best_step=best_step,
            best_weights=best_weights,
        )
        atomic(out / f"step-{step:08d}.pt", lambda path: torch.save(payload, path))
        for p in snapshots(out)[2:]:
            p.unlink()

    order = None
    old = -1
    begin = time.monotonic()
    for i in range(start, total):
        epoch, pos = divmod(i, per_epoch)
        if old != epoch:
            order = list(range(len(rows)))
            random.Random(733 + epoch).shuffle(order)
            old = epoch
        group = [rows[j] for j in order[pos * effective : (pos + 1) * effective]]
        step = i + 1
        torch.manual_seed(2026 + step)
        for g in optimizer.param_groups:
            g["lr"] = (
                lr
                * min(1, step / max(1, min(100, total // 10)))
                * (0.1 + 0.9 * (1 + math.cos(math.pi * i / total)) / 2)
            )
        m.net.train()
        while True:
            optimizer.zero_grad(set_to_none=True)
            cost = 0.0
            try:
                for j in range(0, len(group), batch):
                    part = group[j : j + batch]
                    v = loss(part) * len(part) / len(group)
                    if not torch.isfinite(v):
                        raise RuntimeError("Nonfinite loss, check your audio.")
                    scaler.scale(v).backward()
                    cost += v.detach().item()
                break
            except torch.cuda.OutOfMemoryError:
                if batch <= 1:
                    raise
                batch //= 2
                optimizer.zero_grad(set_to_none=True)
                print("Reducing batch to", batch, flush=True)
            gc.collect()
            torch.cuda.empty_cache()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(
            list(params.values()), 1.0, error_if_nonfinite=not fp16
        )
        prev_scale=scaler.get_scale()
        scaler.step(optimizer)
        scaler.update()
        if fp16 and scaler.get_scale()<prev_scale and a.mode=="smoke":
            raise RuntimeError("Skipped CUDA update. Try a smaller GradScaler initial scale.")
        if step == start + 1 or step % 10 == 0 or step == total:
            print(
                f"Step {step}/{total} loss={cost:.4f} seconds/step={(time.monotonic() - begin) / (step - start):.2f}",
                flush=True,
            )
        if step == 1 or step % a.save_every == 0 or step == total or a.mode == "smoke":
            if not (
                step % max(50, a.save_every * 4) == 0
                or step == total
                or a.mode == "smoke"
            ):
                save(step)
        if step % max(50, a.save_every * 4) == 0 or step == total or a.mode == "smoke":
            m.net.eval()
            with torch.no_grad():
                dev = sets["validation"]
                dev = dev[:64]
                val = sum(loss([r]).item() for r in dev) / len(dev)
            if not math.isfinite(val):
                raise RuntimeError("Nonfinite validation loss")
            if val < best:
                best = val
                best_step = step
                best_weights = weights()
            print("Validation", round(val, 5), "best step", best_step, flush=True)
            save(step)
    if best_weights is None:
        best_weights = weights()
        best_step = total
    restore(params, best_weights)
    m.net.eval()
    return dict(
        device=device,
        gpu=torch.cuda.get_device_name(0) if gpu else None,
        peak_MiB=round(torch.cuda.max_memory_allocated()/2**20,1) if gpu else 0,
        steps=total,
        best_step=best_step,
        trainable=sum(p.numel() for p in params.values()),
    )


def run(a):
    if a.cpu:
        device = "cpu"
    elif torch.cuda.is_available():
        device = "cuda"
    else:
        raise RuntimeError(
            "No GPU. Select a GPU runtime in Colab, or --cpu for a local test."
        )
    print(
        "Device",
        torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
        flush=True,
    )
    torch.manual_seed(733)
    torch.set_num_threads(2)
    a.cache = a.cache.resolve()
    a.cache.mkdir(exist_ok=True, parents=True)
    sets, sig = prepare(a.cache, a.mode, a.custom)
    out = a.output.resolve() / a.run_id / a.mode / a.model
    out.mkdir(exist_ok=True, parents=True)
    cfg = dict(
        format=1, model=a.model, mode=a.mode, data=sig, epochs=a.epochs, revisions=REVS
    )
    signature = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
    if (out / "config.json").exists() and json.loads((out / "config.json").read_text())[
        "signature"
    ] != signature:
        raise RuntimeError(
            "Run ID already in use for different data or settings. Change RUN_ID."
        )
    dump(
        out / "config.json",
        dict(cfg, signature=signature, counts={k: len(v) for k, v in sets.items()}),
    )
    lite = a.model == "lite"
    if lite:
        from .lite import Lite

        m = Lite(a.cache, device)
    else:
        from .whisper import Whisper, convert

        m = Whisper(a.cache, device, a.model)
    stats = train(m, a, sets, out, signature, device)
    test = sets["test"]

    def evaluate(path, tag):
        report = out / (tag + ".json")
        if report.exists() and json.loads(report.read_text())["signature"] == signature:
            return json.loads(report.read_text())["metrics"]
        print("Evaluating", tag, len(test), flush=True)
        partial = out / (tag + "-partial.json")
        guesses = (
            json.loads(partial.read_text(encoding="utf8")) if partial.exists() else []
        )
        for j in range(len(guesses), len(test), 128):
            guesses.extend(m.predict(path, test[j : j + 128]))
            dump(partial, guesses)
            print(tag, len(guesses), "/", len(test), flush=True)
        measures = metrics([t for _, t in test], guesses)
        dump(
            out / (tag + "-predictions.json"),
            [
                dict(id=p.stem, reference=t, prediction=h)
                for (p, t), h in zip(test, guesses)
            ],
        )
        dump(report, dict(signature=signature, metrics=measures))
        partial.unlink(missing_ok=True)
        return measures

    with tempfile.TemporaryDirectory(dir=a.cache) as d:
        tmp = Path(d)
        if lite:
            m.runtime.close()
            before = evaluate(m.base.parent, "baseline")
        else:
            m.net.cpu()
            gc.collect()
            torch.cuda.empty_cache()
            if not (out / "baseline.json").exists():
                convert(m.base, tmp / "base")
            before = evaluate(tmp / "base", "baseline")
            shutil.rmtree(tmp / "base", ignore_errors=True)
        package = tmp / "offline"
        package.mkdir()
        path = package / "models"
        if lite:
            m.export(path)
        else:
            m.export(path, out / "adapter")
        after = evaluate(path, "trained")
        summary = dict(
            model=a.model,
            mode=a.mode,
            data=sig,
            **stats,
            baseline=before,
            trained=after,
            improved_wer=after["wer_pct"] < before["wer_pct"],
        )
        dump(package / "metrics.json", summary)
        root = Path(__file__).resolve().parents[1]
        for file in [
            "raha/offline.py",
            "LICENSE",
            "NOTICE.md",
            "Whisper-LICENSE",
            "Apache-2.0.txt",
            "offline/README-FA.md",
        ]:
            shutil.copy2(root / file, package / Path(file).name)
        if lite:
            shutil.copytree(root / "native", package / "native")
        else:
            shutil.copy2(
                root / "offline/requirements.txt", package / "requirements.txt"
            )
        archive = shutil.make_archive(str(tmp / "result"), "zip", package)
        atomic(
            out / ("Raha-" + a.model + "-offline.zip"),
            lambda p: shutil.copyfile(archive, p),
        )
        dump(out / "metrics.json", summary)
        print(json.dumps(summary, indent=2), "\nSaved", out, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=["lite", "base", "small"], required=True)
    p.add_argument("--mode", choices=SIZES, default="smoke")
    p.add_argument("--output", type=Path, default=Path("runs"))
    p.add_argument("--cache", type=Path, default=Path("cache"))
    p.add_argument("--custom", type=Path)
    p.add_argument("--run-id", default="fa01")
    p.add_argument("--batch", type=int, choices=[0, 1, 2, 4], default=0)
    p.add_argument("--epochs", type=int, default=1)
    p.add_argument("--save-every", type=int, default=25)
    p.add_argument("--cpu", action="store_true")
    a = p.parse_args()
    if (
        min(a.save_every, a.epochs) < 1
        or not a.run_id.replace("-", "").replace("_", "").isalnum()
    ):
        p.error("Invalid settings")
    run(a)
