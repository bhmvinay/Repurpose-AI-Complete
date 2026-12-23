"""Measure faster-whisper large-v3 (fp16) peak VRAM on an NVIDIA T4 GPU (Google Colab / CUDA host).

Why nvidia-smi polling: faster-whisper runs on CTranslate2, which allocates GPU memory
outside PyTorch's CUDA caching allocator, so torch.cuda.max_memory_allocated() alone
misses Whisper VRAM. This script polls `nvidia-smi --query-gpu=memory.used` in a
background thread at 50 ms intervals during model load and all 40 LibriSpeech test-clean
utterances (seed=42), matching the existing CPU/GPU Whisper protocol.

Dependencies:
  pip install -q faster-whisper jiwer soundfile nvidia-cublas-cu12 nvidia-cudnn-cu12

Run on a T4 GPU:
  python measure_whisper_t4_vram.py
"""
from __future__ import annotations

import ctypes
import glob
import json
import os
import random
import re
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import jiwer
import soundfile as sf


def preload_cuda12_libs() -> None:
    """Preload cuBLAS/cuDNN 12 .so libraries if running on a CUDA 13 Colab image."""
    for pattern in ("/usr/local/lib/python*/dist-packages/nvidia/cublas/lib/libcublas*.so*",
                    "/usr/local/lib/python*/dist-packages/nvidia/cudnn/lib/libcudnn*.so*"):
        for path in sorted(glob.glob(pattern)):
            try:
                ctypes.CDLL(path, mode=ctypes.RTLD_GLOBAL)
            except OSError:
                pass


def normalize_en(text: str) -> str:
    t = (text or "").lower()
    t = re.sub(r"[^a-z0-9'\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def query_gpu_mem_mb() -> float:
    out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
        text=True,
    ).strip().splitlines()[0]
    return float(out.strip())


def load_librispeech_40(cache_dir: Path, n_select: int = 40, seed: int = 42) -> list[dict]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    pool = []
    for offset in (0, 100, 200):
        url = (
            "https://datasets-server.huggingface.co/rows"
            f"?dataset=openslr/librispeech_asr&config=clean&split=test&offset={offset}&length=100"
        )
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for item in data.get("rows", []):
            row = item["row"]
            audio_list = row.get("audio") or []
            if audio_list:
                pool.append({
                    "id": str(row["id"]),
                    "text": str(row["text"]).strip(),
                    "src": str(audio_list[0]["src"]),
                })
    selected = random.Random(seed).sample(pool, n_select)
    for it in selected:
        dest = cache_dir / f"{it['id']}.flac"
        if not dest.exists() or dest.stat().st_size == 0:
            urllib.request.urlretrieve(it["src"], dest)
        it["path"] = str(dest)
    return selected


def main() -> None:
    preload_cuda12_libs()
    from faster_whisper import WhisperModel

    baseline_mb = query_gpu_mem_mb()
    peak_mb = baseline_mb
    stop_event = threading.Event()

    def sampler() -> None:
        nonlocal peak_mb
        while not stop_event.is_set():
            try:
                cur = query_gpu_mem_mb()
                if cur > peak_mb:
                    peak_mb = cur
            except Exception:
                pass
            time.sleep(0.05)

    t_poll = threading.Thread(target=sampler, daemon=True)
    t_poll.start()

    selected = load_librispeech_40(Path("_librispeech_cache"), n_select=40, seed=42)

    t_load = time.perf_counter()
    model = WhisperModel("large-v3", device="cuda", compute_type="float16")
    load_s = time.perf_counter() - t_load
    after_load_mb = query_gpu_mem_mb()

    refs, hyps = [], []
    total_audio_s, total_proc_s = 0.0, 0.0
    for item in selected:
        arr, sr = sf.read(item["path"], dtype="float32")
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        dur = len(arr) / float(sr)
        t0 = time.perf_counter()
        segs, _ = model.transcribe(arr, language="en", beam_size=5, vad_filter=True)
        hyp = " ".join(s.text.strip() for s in segs).strip()
        proc_s = time.perf_counter() - t0
        total_audio_s += dur
        total_proc_s += proc_s
        refs.append(normalize_en(item["text"]))
        hyps.append(normalize_en(hyp))

    stop_event.set()
    t_poll.join(timeout=2.0)

    wer = float(jiwer.wer(refs, hyps))
    out = {
        "model": "faster-whisper/large-v3",
        "device": "cuda",
        "compute_type": "float16",
        "n_utterances": len(selected),
        "seed": 42,
        "load_seconds": round(load_s, 3),
        "baseline_gpu_mem_mb": round(baseline_mb, 1),
        "after_load_gpu_mem_mb": round(after_load_mb, 1),
        "peak_gpu_mem_mb": round(peak_mb, 1),
        "delta_peak_gpu_mem_mb": round(peak_mb - baseline_mb, 1),
        "total_audio_s": round(total_audio_s, 2),
        "total_proc_s": round(total_proc_s, 2),
        "real_time_factor": round(total_proc_s / max(total_audio_s, 1e-6), 3),
        "corpus_wer_normalized": round(wer, 4),
    }
    Path("whisper_gpu_vram.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
