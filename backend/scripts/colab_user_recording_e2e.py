"""Colab T4 script: run your own audio/video recording through Whisper large-v3 + Qwen2.5-7B-Instruct.

Produces unedited outputs saved to `user_recording_e2e_outputs.json`:
  1. Transcript  (faster-whisper/large-v3, fp16, vad_filter=True, beam_size=5)
  2. Summary     (Qwen/Qwen2.5-7B-Instruct, 4-bit NF4, greedy)
  3. Blog post   (Qwen/Qwen2.5-7B-Instruct, 4-bit NF4, greedy)
  4. X Thread    (Qwen/Qwen2.5-7B-Instruct, 4-bit NF4, greedy)

How to run in Google Colab (T4 GPU runtime):
  !pip install -q transformers==4.45.2 accelerate bitsandbytes sentencepiece \\
      faster-whisper soundfile nvidia-cublas-cu12 nvidia-cudnn-cu12
  # Upload your recording (e.g. my_recording.mp4 / .wav / .m4a) via Colab's Files panel,
  # then run:
  !python colab_user_recording_e2e.py my_recording.mp4
"""
from __future__ import annotations

import ctypes
import glob
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import soundfile as sf
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig


def preload_cuda12_libs() -> None:
    """Required on Colab CUDA 13 images where CTranslate2 needs cuBLAS/cuDNN 12."""
    for pattern in (
        "/usr/local/lib/python*/dist-packages/nvidia/cublas/lib/libcublas*.so*",
        "/usr/local/lib/python*/dist-packages/nvidia/cudnn/lib/libcudnn*.so*",
    ):
        for path in sorted(glob.glob(pattern)):
            try:
                ctypes.CDLL(path, mode=ctypes.RTLD_GLOBAL)
            except OSError:
                pass


def extract_16k_mono_wav(media_path: Path, wav_path: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(media_path), "-vn", "-ac", "1", "-ar", "16000", str(wav_path)],
        check=True,
    )


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python colab_user_recording_e2e.py <path_to_audio_or_video>")
    media_path = Path(sys.argv[1])
    assert media_path.exists(), f"File not found: {media_path}"

    # 1. Whisper large-v3 transcription
    preload_cuda12_libs()
    from faster_whisper import WhisperModel

    with tempfile.TemporaryDirectory() as td:
        wav_path = Path(td) / "audio_16k_mono.wav"
        extract_16k_mono_wav(media_path, wav_path)
        audio_arr, sr = sf.read(str(wav_path), dtype="float32")
        if audio_arr.ndim > 1:
            audio_arr = audio_arr.mean(axis=1)
        duration_s = len(audio_arr) / float(sr)

    wmodel = WhisperModel("large-v3", device="cuda", compute_type="float16")
    segs, winfo = wmodel.transcribe(audio_arr, language=None, beam_size=5, vad_filter=True)
    transcript = " ".join(s.text.strip() for s in segs).strip()
    del wmodel
    torch.cuda.empty_cache()

    # 2. Qwen2.5-7B-Instruct (4-bit NF4, greedy) for Summary, Blog, and X Thread
    model_id = "Qwen/Qwen2.5-7B-Instruct"
    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
    )
    tok = AutoTokenizer.from_pretrained(model_id)
    mod = AutoModelForCausalLM.from_pretrained(model_id, quantization_config=bnb_cfg, device_map="auto")
    mod.eval()

    def gen(system_prompt: str, max_new_tokens: int) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": transcript},
        ]
        inp = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt").to(mod.device)
        with torch.no_grad():
            out_ids = mod.generate(inp, max_new_tokens=max_new_tokens, do_sample=False)
        return tok.decode(out_ids[0][inp.shape[-1]:], skip_special_tokens=True).strip()

    summary = gen("Write a concise factual summary based only on the source transcript. Return only the summary.", 180)
    blog = gen("Write a short, well-structured blog post grounded strictly in the source transcript. Do not add facts.", 450)
    thread = gen("Write a 4-tweet X thread (each tweet <= 280 characters) grounded strictly in the source transcript.", 350)

    result = {
        "input_file": media_path.name,
        "audio_seconds": round(duration_s, 2),
        "whisper_model": "faster-whisper/large-v3 (cuda, float16, beam_size=5, vad_filter=True)",
        "detected_language": winfo.language,
        "detected_language_probability": round(float(winfo.language_probability), 4),
        "transcript_unedited": transcript,
        "llm_model": f"{model_id} (4-bit NF4, greedy)",
        "summary_unedited": summary,
        "blog_unedited": blog,
        "thread_unedited": thread,
    }
    out_path = Path("user_recording_e2e_outputs.json")
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {out_path}")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
