"""Part A: CPU-only Whisper large-v3 benchmark (int8) on 40 LibriSpeech test-clean utterances.

Runs strictly in the isolated backend/.venv_whisper environment.
NOTE: LibriSpeech test-clean is clean read English speech, NOT noisy creator audio.
CPU int8 quantization is used because no NVIDIA CUDA GPU is present on this host.

Outputs:
  - backend/scripts/eval_out/whisper_cpu_benchmark.json
  - backend/scripts/eval_out/whisper_cpu_raw.csv
"""
from __future__ import annotations

import csv
import hashlib
import json
import platform
import random
import re
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

import jiwer
import numpy as np
import psutil
import soundfile as sf
from faster_whisper import WhisperModel

SCRIPT_DIR = Path(__file__).resolve().parent
OUT_DIR = SCRIPT_DIR / "eval_out"
CACHE_DIR = OUT_DIR / "_librispeech_cache"
LIBRISPEECH_URL = "https://www.openslr.org/resources/12/test-clean.tar.gz"
MODEL_ID = "large-v3"
N_UTTERANCES = 40
SEED = 42


def normalize_en(text: str) -> str:
    """Standard English WER normalization (lowercase, strip punctuation, collapse spaces)."""
    t = (text or "").lower()
    t = re.sub(r"[^a-z0-9'\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def load_librispeech_test_clean(n_select: int = N_UTTERANCES, seed: int = SEED) -> list[dict]:
    """Fetch 40 LibriSpeech test-clean utterances via Hugging Face Datasets Server API (no pyarrow)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    pool = []
    for offset in (0, 100, 200):
        url = (
            "https://datasets-server.huggingface.co/rows"
            f"?dataset=openslr/librispeech_asr&config=clean&split=test&offset={offset}&length=100"
        )
        print(f"Fetching LibriSpeech metadata offset={offset}...", flush=True)
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for item in data.get("rows", []):
            row = item["row"]
            audio_list = row.get("audio") or []
            if not audio_list:
                continue
            pool.append({
                "id": str(row["id"]),
                "text": str(row["text"]).strip(),
                "src": str(audio_list[0]["src"]),
            })
    assert len(pool) >= n_select, f"Expected >= {n_select} utterances, got {len(pool)}"
    selected = random.Random(seed).sample(pool, n_select)
    print(f"Downloading {n_select} selected .flac clips (from pool={len(pool)}, seed={seed})...", flush=True)
    for it in selected:
        dest = CACHE_DIR / f"{it['id']}.flac"
        if not dest.exists() or dest.stat().st_size == 0:
            urllib.request.urlretrieve(it["src"], dest)
        it["path"] = str(dest)
    print(f"All {len(selected)} .flac clips ready.", flush=True)
    return selected


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    proc = psutil.Process()
    peak_rss_mb = proc.memory_info().rss / (1024**2)

    def update_peak() -> float:
        nonlocal peak_rss_mb
        rss = proc.memory_info().rss / (1024**2)
        if rss > peak_rss_mb:
            peak_rss_mb = rss
        return peak_rss_mb

    print(f"Environment: Python {sys.version.split()[0]}, {platform.platform()}", flush=True)
    selected = load_librispeech_test_clean(N_UTTERANCES, SEED)
    update_peak()

    print(f"Loading faster-whisper '{MODEL_ID}' (device=cpu, compute_type=int8)...", flush=True)
    t_load = time.perf_counter()
    model = WhisperModel(MODEL_ID, device="cpu", compute_type="int8")
    load_seconds = time.perf_counter() - t_load
    update_peak()
    print(f"Model loaded in {load_seconds:.2f}s (RSS={peak_rss_mb:.1f} MB)", flush=True)

    rows = []
    total_audio_s = 0.0
    total_proc_s = 0.0

    for i, item in enumerate(selected, start=1):
        audio_arr, sr = sf.read(item["path"], dtype="float32")
        if audio_arr.ndim > 1:
            audio_arr = audio_arr.mean(axis=1)
        dur_s = len(audio_arr) / float(sr)

        t0 = time.perf_counter()
        segments, info = model.transcribe(audio_arr, language="en", beam_size=5, vad_filter=True)
        hyp = " ".join(s.text.strip() for s in segments).strip()
        proc_s = time.perf_counter() - t0
        update_peak()

        ref_norm = normalize_en(item["text"])
        hyp_norm = normalize_en(hyp)
        utt_wer = float(jiwer.wer(ref_norm, hyp_norm)) if ref_norm else 0.0
        rtf = proc_s / max(dur_s, 1e-6)

        total_audio_s += dur_s
        total_proc_s += proc_s

        rows.append({
            "idx": i,
            "utterance_id": item["id"],
            "duration_seconds": round(dur_s, 3),
            "inference_seconds": round(proc_s, 3),
            "rtf": round(rtf, 3),
            "wer_normalized": round(utt_wer, 4),
            "reference_raw": item["text"],
            "hypothesis_raw": hyp,
            "reference_norm": ref_norm,
            "hypothesis_norm": hyp_norm,
        })
        print(f"[{i:02d}/{N_UTTERANCES}] dur={dur_s:.2f}s proc={proc_s:.2f}s rtf={rtf:.2f} wer={utt_wer:.4f} peak_rss={peak_rss_mb:.0f}MB", flush=True)

    overall_wer = float(jiwer.wer([r["reference_norm"] for r in rows], [r["hypothesis_norm"] for r in rows]))
    overall_rtf = total_proc_s / max(total_audio_s, 1e-6)

    raw_csv = OUT_DIR / "whisper_cpu_raw.csv"
    with raw_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    summary = {
        "model": f"faster-whisper/{MODEL_ID}",
        "device": "cpu",
        "compute_type": "int8",
        "vad_filter": True,
        "beam_size": 5,
        "language": "en",
        "dataset": "openslr/librispeech_asr (clean, test, HF Datasets Server API offset 0..299 -> sample 40, seed=42)",
        "audio_domain_note": "Clean read English speech (LibriSpeech test-clean), NOT noisy creator audio; evaluated on CPU int8 (no CUDA GPU available).",
        "n_utterances": len(rows),
        "total_audio_seconds": round(total_audio_s, 3),
        "total_inference_seconds": round(total_proc_s, 3),
        "model_load_seconds": round(load_seconds, 3),
        "corpus_wer_normalized": round(overall_wer, 4),
        "mean_utterance_wer": round(float(np.mean([r["wer_normalized"] for r in rows])), 4),
        "real_time_factor": round(overall_rtf, 3),
        "peak_process_rss_mb": round(peak_rss_mb, 2),
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "raw_csv_sha256": hashlib.sha256(raw_csv.read_bytes()).hexdigest().upper(),
    }
    out_json = OUT_DIR / "whisper_cpu_benchmark.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== DONE ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
