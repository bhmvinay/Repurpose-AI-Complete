"""Benchmark real creator video/audio clips on FFmpeg preprocessing and Whisper large-v3 (CPU int8).

Evaluates 60-second segments (01:00-02:00) downloaded strictly locally into test_videos/creator_eval/:
  - drbro_kn_60s.mp4   (Dr Bro, Kannada, no reference subtitles -> RTF/timing/detected language only)
  - mrbeast_en_60s.mp4 (MrBeast, English, creator-uploaded en.vtt -> RTF/timing + subtitle-ref WER)
  - aayush_hi_60s.mp4  (Aayush Sapra, Hindi, auto-captions only -> RTF/timing/detected language only)

NOTE: Downloaded YouTube clips and full transcripts remain strictly local and are NOT committed to Git.
Only aggregate metrics, timings, and non-copyrighted metadata are written to
results/revision/creator_media_benchmark.json.

Run with:
  backend\\.venv_whisper\\Scripts\\python.exe backend\\scripts\\run_creator_media_benchmark.py
"""
from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import jiwer
import psutil
import soundfile as sf
from faster_whisper import WhisperModel

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CLIP_DIR = REPO_ROOT / "test_videos" / "creator_eval"
OUT_JSON = REPO_ROOT / "results" / "revision" / "creator_media_benchmark.json"
LOCAL_TRANSCRIPTS_JSON = CLIP_DIR / "local_transcripts_DO_NOT_COMMIT.json"

MODEL_ID = "large-v3"
SEGMENT_START_S = 60.0
SEGMENT_END_S = 120.0

CLIPS = [
    {
        "label": "drbro_kn",
        "video_id": "NoGyCV2SLBg",
        "creator": "Dr Bro",
        "expected_language": "kn",
        "filename": "drbro_kn_60s.mp4",
        "vtt_file": None,
        "reference_type": "none",
    },
    {
        "label": "mrbeast_en",
        "video_id": "hUYP14z7zOQ",
        "creator": "MrBeast",
        "expected_language": "en",
        "filename": "mrbeast_en_60s.mp4",
        "vtt_file": "mrbeast_en.en.vtt",
        "reference_type": "creator_uploaded_subtitles",
    },
    {
        "label": "aayush_hi",
        "video_id": "NoHBRjFbMGc",
        "creator": "Aayush Sapra",
        "expected_language": "hi",
        "filename": "aayush_hi_60s.mp4",
        "vtt_file": None,
        "reference_type": "none",
    },
]


def find_ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def run_timed(cmd: list[str]) -> tuple[float, int, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.perf_counter() - t0
    return dt, proc.returncode, proc.stderr


def normalize_en(text: str) -> str:
    t = (text or "").lower()
    t = re.sub(r"\[.*?\]|\(.*?\)", " ", t)
    t = re.sub(r"[^a-z0-9'\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def parse_vtt_seconds(ts: str) -> float:
    parts = ts.strip().split(":")
    if len(parts) == 3:
        h, m, s = parts
        return int(h) * 3600 + int(m) * 60 + float(s)
    if len(parts) == 2:
        m, s = parts
        return int(m) * 60 + float(s)
    return 0.0


def extract_vtt_segment(vtt_path: Path, start_s: float, end_s: float) -> str:
    text = vtt_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"\r?\n\r?\n", text)
    cues: list[str] = []
    time_re = re.compile(r"(\d{1,2}:\d{2}:\d{2}\.\d+|\d{2}:\d{2}\.\d+)\s*-->\s*(\d{1,2}:\d{2}:\d{2}\.\d+|\d{2}:\d{2}\.\d+)")
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        m = None
        idx = 0
        for i, ln in enumerate(lines):
            m = time_re.search(ln)
            if m:
                idx = i
                break
        if not m:
            continue
        c_start = parse_vtt_seconds(m.group(1))
        c_end = parse_vtt_seconds(m.group(2))
        if c_end <= start_s or c_start >= end_s:
            continue
        # Use midpoint containment so boundary cues aren't double-penalized
        mid = 0.5 * (c_start + c_end)
        if not (start_s <= mid <= end_s):
            continue
        cue_text = " ".join(lines[idx + 1 :])
        cue_text = re.sub(r"<[^>]+>", "", cue_text)
        cue_text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", cue_text)
        cue_text = re.sub(r"\s+", " ", cue_text).strip()
        if cue_text and (not cues or cues[-1] != cue_text):
            cues.append(cue_text)
    return " ".join(cues)


def ffprobe_info(ffmpeg: str, path: Path) -> dict:
    proc = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    err = proc.stderr
    dur = None
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    if m_dur:
        dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
    res = None
    m_res = re.search(r"Video:.*?(\d{3,4}x\d{3,4})", err)
    if m_res:
        res = m_res.group(1)
    fps = None
    m_fps = re.search(r"(\d+(?:\.\d+)?)\s*fps", err)
    if m_fps:
        fps = float(m_fps.group(1))
    return {
        "duration_seconds": round(dur, 3) if dur is not None else None,
        "resolution": res,
        "fps": fps,
        "size_mb": round(path.stat().st_size / (1024**2), 3),
    }


def main() -> None:
    ffmpeg = find_ffmpeg()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    proc = psutil.Process()
    peak_rss_mb = proc.memory_info().rss / (1024**2)

    def update_peak() -> float:
        nonlocal peak_rss_mb
        rss = proc.memory_info().rss / (1024**2)
        if rss > peak_rss_mb:
            peak_rss_mb = rss
        return peak_rss_mb

    print(f"Using ffmpeg: {ffmpeg}", flush=True)
    print(f"Loading faster-whisper '{MODEL_ID}' (cpu, int8)...", flush=True)
    t_load = time.perf_counter()
    model = WhisperModel(MODEL_ID, device="cpu", compute_type="int8")
    load_seconds = time.perf_counter() - t_load
    update_peak()
    print(f"Loaded in {load_seconds:.2f}s (RSS={peak_rss_mb:.1f} MB)", flush=True)

    results = []
    local_transcripts = {}

    with tempfile.TemporaryDirectory() as td:
        for spec in CLIPS:
            vid_path = CLIP_DIR / spec["filename"]
            if not vid_path.exists():
                print(f"SKIP missing {vid_path}", flush=True)
                continue
            info = ffprobe_info(ffmpeg, vid_path)
            dur_s = float(info["duration_seconds"] or 60.0)
            wav_path = Path(td) / f"{spec['label']}.wav"

            stage_defs = {
                "audio_extract_16k_mono": [
                    ffmpeg, "-y", "-i", str(vid_path), "-vn", "-ac", "1", "-ar", "16000", str(wav_path)
                ],
                "silencedetect_m30dB_0p5s": [
                    ffmpeg, "-i", str(vid_path), "-af", "silencedetect=noise=-30dB:d=0.5", "-f", "null", "-"
                ],
                "scene_cut_gt_0p3": [
                    ffmpeg, "-i", str(vid_path), "-filter_complex", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"
                ],
            }

            stages = {}
            silence_events = None
            scene_cuts = None
            for sname, cmd in stage_defs.items():
                times = []
                last_err = ""
                for _ in range(3):
                    dt, rc, err = run_timed(cmd)
                    if rc != 0:
                        raise RuntimeError(f"Stage {sname} failed on {spec['label']} (exit {rc}): {err[-400:]}")
                    times.append(round(dt, 4))
                    last_err = err
                if sname == "silencedetect_m30dB_0p5s":
                    silence_events = len(re.findall(r"silence_start:", last_err))
                if sname == "scene_cut_gt_0p3":
                    scene_cuts = len(re.findall(r"pts_time:", last_err))
                mean_t = sum(times) / len(times)
                stages[sname] = {
                    "runs_seconds": times,
                    "mean_seconds": round(mean_t, 4),
                    "min_seconds": min(times),
                    "max_seconds": max(times),
                    "rtf_mean": round(mean_t / max(dur_s, 1e-6), 4),
                }

            # Whisper transcription (auto-detect language to verify real multilingual behavior)
            audio_arr, sr = sf.read(str(wav_path), dtype="float32")
            if audio_arr.ndim > 1:
                audio_arr = audio_arr.mean(axis=1)
            audio_dur = len(audio_arr) / float(sr)

            t0 = time.perf_counter()
            segments, winfo = model.transcribe(audio_arr, language=None, beam_size=5, vad_filter=True)
            seg_list = list(segments)
            hyp = " ".join(s.text.strip() for s in seg_list).strip()
            proc_s = time.perf_counter() - t0
            update_peak()

            whisper_entry = {
                "audio_seconds": round(audio_dur, 3),
                "inference_seconds": round(proc_s, 3),
                "rtf": round(proc_s / max(audio_dur, 1e-6), 3),
                "detected_language": winfo.language,
                "detected_language_probability": round(float(winfo.language_probability), 4),
                "segment_count": len(seg_list),
                "word_count": len(hyp.split()),
                "reference_type": spec["reference_type"],
                "wer_normalized": None,
            }

            ref_text = None
            if spec["vtt_file"]:
                vtt_path = CLIP_DIR / spec["vtt_file"]
                if vtt_path.exists():
                    ref_text = extract_vtt_segment(vtt_path, SEGMENT_START_S, SEGMENT_END_S)
                    ref_norm = normalize_en(ref_text)
                    hyp_norm = normalize_en(hyp)
                    if ref_norm:
                        wer_val = float(jiwer.wer(ref_norm, hyp_norm))
                        whisper_entry["wer_normalized"] = round(wer_val, 4)
                        whisper_entry["reference_word_count"] = len(ref_norm.split())
                        whisper_entry["hypothesis_word_count_norm"] = len(hyp_norm.split())

            local_transcripts[spec["label"]] = {
                "video_id": spec["video_id"],
                "detected_language": winfo.language,
                "hypothesis": hyp,
                "reference_vtt_segment": ref_text,
            }

            results.append({
                "label": spec["label"],
                "video_id": spec["video_id"],
                "creator": spec["creator"],
                "expected_language": spec["expected_language"],
                "segment_window": "01:00-02:00",
                "media": info,
                "ffmpeg_stages": stages,
                "detected_silence_events": silence_events,
                "detected_scene_cuts": scene_cuts,
                "whisper_cpu_int8": whisper_entry,
            })
            print(
                f"[{spec['label']}] det={winfo.language} ({winfo.language_probability:.2f}) "
                f"dur={audio_dur:.2f}s proc={proc_s:.2f}s rtf={whisper_entry['rtf']:.2f} "
                f"silences={silence_events} cuts={scene_cuts} wer={whisper_entry['wer_normalized']}",
                flush=True,
            )

    LOCAL_TRANSCRIPTS_JSON.write_text(
        json.dumps(local_transcripts, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    summary = {
        "benchmark_type": "real_creator_media_preprocessing_and_whisper_cpu",
        "disclaimer": (
            "Evaluated on three 60-second segments (01:00-02:00) from public YouTube creator videos "
            "kept strictly local (never redistributed). FFmpeg timings reflect signal-preprocessing "
            "runtime only. Whisper ran on CPU int8 (no CUDA GPU). WER is computed ONLY for mrbeast_en "
            "against creator-uploaded English subtitles (NOT a double-checked human verbatim gold "
            "transcript); Kannada (drbro_kn) and Hindi (aayush_hi) report timing and language detection only."
        ),
        "whisper_model": f"faster-whisper/{MODEL_ID}",
        "device": "cpu",
        "compute_type": "int8",
        "vad_filter": True,
        "beam_size": 5,
        "model_load_seconds": round(load_seconds, 3),
        "peak_process_rss_mb": round(peak_rss_mb, 2),
        "hardware": {
            "platform": platform.platform(),
            "cpu_physical_cores": psutil.cpu_count(logical=False),
            "cpu_logical_cores": psutil.cpu_count(logical=True),
            "ram_gib": round(psutil.virtual_memory().total / (1024**3), 2),
            "python_version": sys.version.split()[0],
            "ffmpeg_binary": Path(ffmpeg).name,
        },
        "clips": results,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {OUT_JSON} SHA256={hashlib.sha256(OUT_JSON.read_bytes()).hexdigest().upper()}", flush=True)


if __name__ == "__main__":
    main()
