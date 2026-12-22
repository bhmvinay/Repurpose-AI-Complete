"""Benchmark the exact FFmpeg preprocessing stages used by video_editor_service.py.

Uses a deterministic synthetic 30-second 1280x720 30fps MP4 generated via FFmpeg
(testsrc + sine audio with 2s silence) because no creator test_videos/ corpus is present.
Measures signal-preprocessing runtime only — NOT real creator footage or semantic highlight accuracy.

Saves raw output to results/revision/ffmpeg_stage_benchmark.json.
"""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
import psutil

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_PATH = REPO_ROOT / "results" / "revision" / "ffmpeg_stage_benchmark.json"


def run_timed(cmd: list[str]) -> tuple[float, int, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.perf_counter() - t0
    return dt, proc.returncode, proc.stderr


def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    stages = {}

    with tempfile.TemporaryDirectory() as td:
        vid = Path(td) / "synthetic_30s_720p.mp4"
        wav = Path(td) / "extracted_audio.wav"

        # Generate deterministic 30s 1280x720 30fps video with a 2s silent gap (10s..12s).
        gen_cmd = [
            ffmpeg, "-y",
            "-f", "lavfi", "-i", "testsrc=duration=30:size=1280x720:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=30",
            "-af", "volume=enable='between(t,10,12)':volume=0",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            str(vid),
        ]
        dt_gen, rc_gen, err_gen = run_timed(gen_cmd)
        if rc_gen != 0:
            raise RuntimeError(f"Synthetic video generation failed: {err_gen[-500:]}")
        size_mb = vid.stat().st_size / (1024**2)

        # Run each actual preprocessing stage 3 times and report mean/min/max.
        stage_defs = {
            "audio_extract_16k_mono": [
                ffmpeg, "-y", "-i", str(vid), "-vn", "-ac", "1", "-ar", "16000", str(wav)
            ],
            "silencedetect_m30dB_0p5s": [
                ffmpeg, "-i", str(vid), "-af", "silencedetect=noise=-30dB:d=0.5", "-f", "null", "-"
            ],
            "scene_cut_gt_0p3": [
                ffmpeg, "-i", str(vid), "-filter_complex", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"
            ],
        }

        for name, cmd in stage_defs.items():
            times = []
            for _ in range(3):
                dt, rc, _ = run_timed(cmd)
                if rc != 0:
                    raise RuntimeError(f"Stage {name} failed with exit {rc}")
                times.append(round(dt, 4))
            stages[name] = {
                "runs_seconds": times,
                "mean_seconds": round(sum(times) / len(times), 4),
                "min_seconds": min(times),
                "max_seconds": max(times),
                "rtf_mean": round((sum(times) / len(times)) / 30.0, 4),
            }

    out = {
        "benchmark_type": "synthetic_ffmpeg_preprocessing_microbenchmark",
        "disclaimer": (
            "Measured on a synthetic 30s 1280x720 30fps FFmpeg testsrc+sine clip (no real creator "
            "test_videos/ available). Reflects FFmpeg signal-preprocessing runtime only, NOT semantic "
            "highlight detection or real creator video rendering."
        ),
        "input_spec": {
            "duration_seconds": 30.0,
            "resolution": "1280x720",
            "fps": 30,
            "size_mb": round(size_mb, 3),
        },
        "hardware": {
            "platform": platform.platform(),
            "cpu_physical_cores": psutil.cpu_count(logical=False),
            "cpu_logical_cores": psutil.cpu_count(logical=True),
            "ram_gib": round(psutil.virtual_memory().total / (1024**3), 2),
            "python_version": sys.version.split()[0],
            "ffmpeg_binary": Path(ffmpeg).name,
        },
        "stages": stages,
    }
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved {OUT_PATH} SHA256={hashlib.sha256(OUT_PATH.read_bytes()).hexdigest().upper()}")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
