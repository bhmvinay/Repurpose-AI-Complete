"""End-to-end benchmark for the existing Repurpose.ai pipeline.

Stages:
  T_upload  - existing LocalStorageBackend.save()
  T_STT     - existing AIProvider.transcribe()
  T_NLP     - existing AIProvider.summarize()
  T_gen     - existing AIProvider.generate_caption()
  T_post    - existing AIProvider.generate_hashtags()

T_total = T_upload + T_STT + T_NLP + T_gen + T_post.
For text inputs, T_upload and T_STT are not applicable and are left blank.
"""

from __future__ import annotations

import argparse
import csv
import platform
import shutil
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Iterable


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.services.ai_provider import get_ai_provider
from app.services.storage_service import LocalStorageBackend
from app.services.video_editor_service import VideoEditorService

try:
    import psutil
except ImportError:
    psutil = None

# Public GPT-4o API pricing constant. This script does not fill token or cost
# values unless usage data is returned by the live provider.
GPT4O_INPUT_USD_PER_MILLION = 2.50
GPT4O_OUTPUT_USD_PER_MILLION = 10.00


RAW_FIELDS = [
    "timestamp", "run_mode", "run_index", "input_id", "input_type", "input_path",
    "input_duration_seconds", "input_word_count", "stage", "t_upload_seconds",
    "t_stt_seconds", "t_nlp_seconds", "t_gen_seconds", "t_post_seconds",
    "t_total_seconds", "provider_mode", "whisper_runtime", "cpu_model", "gpu_model",
    "ram_gb", "peak_ram_mb", "peak_system_ram_mb", "peak_gpu_memory_mb",
    "gpt4o_input_tokens", "gpt4o_output_tokens", "gpt4o_cost_usd", "error",
]

SUMMARY_FIELDS = [
    "run_mode", "input_type", "stage", "mean_seconds", "std_seconds", "sample_count",
]


def cpu_model() -> str:
    value = platform.processor().strip()
    if value:
        return value
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                return str(value).strip()
        except Exception:
            pass
    try:
        import os
        if os.path.exists("/proc/cpuinfo"):
            for line in open("/proc/cpuinfo", "r", encoding="utf-8", errors="replace"):
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return "UNKNOWN"


def hardware_info() -> dict:
    gpu_model = "NONE"
    ram_gb = None
    try:
        import torch
        if torch.cuda.is_available():
            gpu_model = torch.cuda.get_device_name(0)
    except Exception:
        pass

    if gpu_model == "NONE":
        try:
            output = subprocess.run(
                ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                capture_output=True, text=True, timeout=5,
            )
            if output.returncode == 0 and output.stdout.strip():
                gpu_model = output.stdout.strip().splitlines()[0]
        except Exception:
            pass

    try:
        if psutil:
            ram_gb = round(psutil.virtual_memory().total / (1024 ** 3), 2)
        elif sys.platform == "win32":
            output = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"],
                capture_output=True, text=True, timeout=10,
            )
            if output.returncode == 0 and output.stdout.strip():
                ram_gb = round(int(output.stdout.strip()) / (1024 ** 3), 2)
        elif Path("/proc/meminfo").exists():
            for line in open("/proc/meminfo", "r", encoding="utf-8"):
                if line.startswith("MemTotal:"):
                    ram_gb = round(int(line.split()[1]) / (1024 ** 2), 2)
                    break
    except Exception:
        pass
    return {"cpu_model": cpu_model(), "gpu_model": gpu_model, "ram_gb": ram_gb}


def peak_ram_mb() -> tuple[float | None, float | None]:
    if psutil:
        try:
            process_mb = psutil.Process().memory_info().rss / (1024 ** 2)
            system_mb = psutil.virtual_memory().used / (1024 ** 2)
            return round(process_mb, 2), round(system_mb, 2)
        except Exception:
            pass

    if sys.platform == "win32":
        try:
            import os
            import ctypes
            import ctypes.wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", ctypes.wintypes.DWORD),
                    ("PageFaultCount", ctypes.wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            process = ctypes.windll.kernel32.GetCurrentProcess()
            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            if ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), counters.cb):
                process_mb = counters.PeakWorkingSetSize / (1024 ** 2)
            else:
                process_mb = None

            output = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "@((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory)"],
                capture_output=True, text=True, timeout=10,
            )
            if output.returncode == 0 and output.stdout.strip():
                free_kb = int(output.stdout.strip().splitlines()[0])
                total_output = subprocess.run(
                    ["powershell", "-NoProfile", "-Command",
                     "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"],
                    capture_output=True, text=True, timeout=10,
                )
                if total_output.returncode == 0 and total_output.stdout.strip():
                    system_mb = (int(total_output.stdout.strip()) - free_kb * 1024) / (1024 ** 2)
                else:
                    system_mb = None
            else:
                system_mb = None

            return (
                round(process_mb, 2) if process_mb is not None else None,
                round(system_mb, 2) if system_mb is not None else None,
            )
        except Exception:
            pass

    return None, None


def peak_gpu_memory_mb(reset: bool = True) -> float | None:
    try:
        import torch
        if not torch.cuda.is_available():
            return None
        if reset:
            torch.cuda.reset_peak_memory_stats()
        return round(torch.cuda.max_memory_allocated() / (1024 ** 2), 2)
    except Exception:
        return None


def video_duration(path: Path) -> float:
    try:
        info = VideoEditorService.get_media_info(str(path))
        return float(info.get("duration", 0.0) or 0.0)
    except Exception:
        return 0.0


def discover_videos() -> list[Path]:
    candidates = []
    search_dirs = [
        BACKEND_DIR / "uploads" / "samples",
        BACKEND_DIR / "uploads" / "uploads",
        PROJECT_DIR / "scratch",
    ]
    for directory in search_dirs:
        if directory.exists():
            candidates.extend(sorted(directory.glob("*.mp4")))
    return candidates


def generate_video_inputs(source: Path, output_dir: Path) -> list[dict]:
    """Create 3 video inputs for each of 1, 5, and 10 minutes when ffmpeg is usable."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return []

    items = []
    for duration_minutes in (1, 5, 10):
        for replica in range(1, 4):
            output = output_dir / f"video_{duration_minutes}m_{replica}.mp4"
            if not output.exists():
                command = [
                    ffmpeg,
                    "-y",
                    "-stream_loop", "-1",
                    "-i", str(source),
                    "-t", str(duration_minutes * 60),
                    "-c:v", "libx264", "-preset", "ultrafast",
                    "-c:a", "aac", "-avoid_negative_ts", "make_zero",
                    str(output),
                ]
                try:
                    subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=900)
                except Exception:
                    continue
            actual_duration = video_duration(output)
            items.append({
                "input_id": output.stem,
                "input_type": f"video_{duration_minutes}m",
                "path": output,
                "duration_seconds": actual_duration,
            })
    return items


def default_text_inputs() -> list[dict]:
    samples = [
        (
            "text_short",
            "A practical guide to repurposing one interview into social posts, a blog, and an email newsletter. "
            "Start by identifying the strongest claim, supporting examples, and a clear call to action.",
        ),
        (
            "text_medium",
            "Remote product teams often lose momentum when decisions are scattered across meetings and chat tools. "
            "A useful operating rhythm is to document the decision, owner, deadline, and assumptions in one shared place. "
            "At the end of each week, the team should review open decisions and remove work that no longer supports the goal. "
            "This reduces status meetings while making priorities easier to verify.",
        ),
        (
            "text_long",
            "Artificial intelligence can help creators turn a single recorded idea into a family of useful assets, but quality "
            "depends on preserving the source argument rather than adding generic enthusiasm. The workflow should begin with "
            "accurate transcription, then identify the central insight, evidence, audience pain, and possible next steps. "
            "Each generated output should match the norms of its platform: concise and visual for short-form video, skimmable "
            "and structured for a blog, conversational for social posts, and direct for email. Human review remains necessary "
            "for factual claims, citations, privacy, and brand voice. A useful benchmark should report upload, speech-to-text, "
            "natural-language processing, content generation, and posting or packaging time separately rather than hiding failures "
            "inside a single total.",
        ),
    ]
    return [
        {"input_id": name, "input_type": name, "path": None,
         "text": text, "word_count": len(text.split())}
        for name, text in samples
    ]


def openai_usage_capture(provider) -> tuple[dict, threading.Lock]:
    """Capture exact live OpenAI usage data from existing provider calls, if available."""
    usage = {"input_tokens": None, "output_tokens": None, "cost_usd": None}
    lock = threading.Lock()

    client = getattr(provider, "client", None)
    chat = getattr(getattr(client, "chat", None), "completions", None)
    original_create = getattr(chat, "create", None)
    if chat is not None and callable(original_create):
        def captured_create(*args, **kwargs):
            response = original_create(*args, **kwargs)
            response_usage = getattr(response, "usage", None)
            input_tokens = getattr(response_usage, "prompt_tokens", None)
            output_tokens = getattr(response_usage, "completion_tokens", None)
            if input_tokens is not None or output_tokens is not None:
                with lock:
                    usage["input_tokens"] = (usage["input_tokens"] or 0) + int(input_tokens or 0)
                    usage["output_tokens"] = (usage["output_tokens"] or 0) + int(output_tokens or 0)
                    usage["cost_usd"] = (
                        usage["input_tokens"] * GPT4O_INPUT_USD_PER_MILLION / 1_000_000
                        + usage["output_tokens"] * GPT4O_OUTPUT_USD_PER_MILLION / 1_000_000
                    )
            return response
        chat.create = captured_create
    return usage, lock


def timed(callable_obj):
    start = time.perf_counter()
    try:
        value = callable_obj()
        elapsed = time.perf_counter() - start
        return elapsed, value, None
    except Exception as exc:
        elapsed = time.perf_counter() - start
        return elapsed, None, f"{type(exc).__name__}: {exc}"


async def upload_file(path: Path) -> tuple[str, str, int]:
    from starlette.datastructures import UploadFile
    with open(path, "rb") as file:
        upload = UploadFile(file=file, filename=path.name)
        backend = LocalStorageBackend(settings.UPLOAD_DIR)
        return await backend.save(upload, "benchmark")


def run_video(provider, item: dict, hardware: dict, run_mode: str, run_index: int) -> dict:
    row = {field: None for field in RAW_FIELDS}
    row.update({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "run_mode": run_mode,
        "run_index": run_index,
        "input_id": item["input_id"],
        "input_type": item["input_type"],
        "input_path": str(item["path"]),
        "input_duration_seconds": item.get("duration_seconds", 0.0) or None,
        "provider_mode": settings.AI_PROVIDER_MODE,
        "whisper_runtime": (
            "hosted_openai_api" if settings.AI_PROVIDER_MODE == "live"
            else "gpu" if whisper_on_gpu()
            else "cpu" if settings.AI_PROVIDER_MODE == "local"
            else "mock"
        ),
        "cpu_model": hardware["cpu_model"],
        "gpu_model": hardware["gpu_model"],
        "ram_gb": hardware["ram_gb"],
    })

    usage, usage_lock = openai_usage_capture(provider)
    process_ram, system_ram = peak_ram_mb()
    row["peak_ram_mb"] = process_ram
    row["peak_system_ram_mb"] = system_ram

    import asyncio

    upload_seconds, uploaded, upload_error = timed(lambda: asyncio.run(upload_file(item["path"])))
    row["t_upload_seconds"] = upload_seconds
    if upload_error:
        row["error"] = "T_upload: " + upload_error

    uploaded_path = uploaded[0] if uploaded else str(item["path"])

    peak_gpu_reset = peak_gpu_memory_mb(reset=True)
    stt_seconds, stt, stt_error = timed(lambda: provider.transcribe(uploaded_path, language=None))
    row["t_stt_seconds"] = stt_seconds
    row["peak_gpu_memory_mb"] = peak_gpu_memory_mb(reset=False)
    if stt_error:
        row["error"] = (row["error"] + "; " if row["error"] else "") + "T_STT: " + stt_error

    source_text = stt.get("text") if isinstance(stt, dict) else None
    row["input_word_count"] = len(source_text.split()) if source_text else None

    nlp_seconds, summary, nlp_error = timed(
        lambda: provider.summarize(source_text or "", max_length=150, style="concise")
    ) if not stt_error else (None, None, "SKIPPED: STT failed")
    row["t_nlp_seconds"] = nlp_seconds
    if nlp_error:
        row["error"] = (row["error"] + "; " if row["error"] else "") + "T_NLP: " + nlp_error

    summary_text = summary.get("text") if isinstance(summary, dict) else None

    gen_seconds, caption, gen_error = timed(
        lambda: provider.generate_caption(summary_text or source_text or "", "Instagram", "professional")
    ) if not nlp_error else (None, None, "SKIPPED: NLP failed")
    row["t_gen_seconds"] = gen_seconds
    if gen_error:
        row["error"] = (row["error"] + "; " if row["error"] else "") + "T_gen: " + gen_error

    post_seconds, hashtags, post_error = timed(
        lambda: provider.generate_hashtags(summary_text or source_text or "", "Instagram", 10)
    ) if not gen_error else (None, None, "SKIPPED: generation failed")
    row["t_post_seconds"] = post_seconds
    if post_error:
        row["error"] = (row["error"] + "; " if row["error"] else "") + "T_post: " + post_error

    measured = [row[name] for name in (
        "t_upload_seconds", "t_stt_seconds", "t_nlp_seconds", "t_gen_seconds", "t_post_seconds"
    )]
    if all(value is not None for value in measured):
        row["t_total_seconds"] = round(sum(measured), 6)

    process_ram, system_ram = peak_ram_mb()
    row["peak_ram_mb"] = max(row["peak_ram_mb"] or 0, process_ram or 0) or None
    row["peak_system_ram_mb"] = max(row["peak_system_ram_mb"] or 0, system_ram or 0) or None

    with usage_lock:
        row["gpt4o_input_tokens"] = usage["input_tokens"]
        row["gpt4o_output_tokens"] = usage["output_tokens"]
        row["gpt4o_cost_usd"] = round(usage["cost_usd"], 8) if usage["cost_usd"] is not None else None

    row["stage"] = "end_to_end"
    return row


def whisper_on_gpu() -> bool:
    try:
        import torch
        return bool(torch.cuda.is_available() and settings.AI_PROVIDER_MODE == "local")
    except Exception:
        return False


def run_text(provider, item: dict, hardware: dict, run_mode: str, run_index: int) -> dict:
    row = {field: None for field in RAW_FIELDS}
    row.update({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "run_mode": run_mode,
        "run_index": run_index,
        "input_id": item["input_id"],
        "input_type": item["input_type"],
        "input_word_count": item["word_count"],
        "provider_mode": settings.AI_PROVIDER_MODE,
        "whisper_runtime": "not_applicable",
        "cpu_model": hardware["cpu_model"],
        "gpu_model": hardware["gpu_model"],
        "ram_gb": hardware["ram_gb"],
    })

    usage, usage_lock = openai_usage_capture(provider)

    source_text = item["text"]
    nlp_seconds, summary, nlp_error = timed(
        lambda: provider.summarize(source_text, max_length=150, style="concise")
    )
    row["t_nlp_seconds"] = nlp_seconds
    if nlp_error:
        row["error"] = "T_NLP: " + nlp_error

    summary_text = summary.get("text") if isinstance(summary, dict) else None

    gen_seconds, caption, gen_error = timed(
        lambda: provider.generate_caption(summary_text or source_text, "Instagram", "professional")
    ) if not nlp_error else (None, None, "SKIPPED: NLP failed")
    row["t_gen_seconds"] = gen_seconds
    if gen_error:
        row["error"] = (row["error"] + "; " if row["error"] else "") + "T_gen: " + gen_error

    post_seconds, hashtags, post_error = timed(
        lambda: provider.generate_hashtags(summary_text or source_text, "Instagram", 10)
    ) if not gen_error else (None, None, "SKIPPED: generation failed")
    row["t_post_seconds"] = post_seconds
    if post_error:
        row["error"] = (row["error"] + "; " if row["error"] else "") + "T_post: " + post_error

    process_ram, system_ram = peak_ram_mb()
    row["peak_ram_mb"] = process_ram
    row["peak_system_ram_mb"] = system_ram

    measured = [row[name] for name in ("t_nlp_seconds", "t_gen_seconds", "t_post_seconds")]
    if all(value is not None for value in measured):
        row["t_total_seconds"] = round(sum(measured), 6)

    with usage_lock:
        row["gpt4o_input_tokens"] = usage["input_tokens"]
        row["gpt4o_output_tokens"] = usage["output_tokens"]
        row["gpt4o_cost_usd"] = round(usage["cost_usd"], 8) if usage["cost_usd"] is not None else None

    row["stage"] = "end_to_end"
    return row


def execute_once(item: dict, hardware: dict, run_mode: str, run_index: int) -> dict:
    provider = get_ai_provider()
    if item["path"] is not None:
        return run_video(provider, item, hardware, run_mode, run_index)
    return run_text(provider, item, hardware, run_mode, run_index)


def write_raw(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RAW_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def write_summary(path: Path, rows: list[dict]) -> None:
    groups: dict[tuple[str, str, str], list[float]] = {}
    stage_names = ("t_upload_seconds", "t_stt_seconds", "t_nlp_seconds", "t_gen_seconds", "t_post_seconds", "t_total_seconds")

    for row in rows:
        for stage in stage_names:
            value = row.get(stage)
            if value is None:
                continue
            key = (row["run_mode"] or "", row["input_type"] or "", stage)
            groups.setdefault(key, []).append(float(value))

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        for (run_mode, input_type, stage), values in sorted(groups.items()):
            mean = sum(values) / len(values)
            if len(values) > 1:
                variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
                std = variance ** 0.5
            else:
                std = 0.0
            writer.writerow({
                "run_mode": run_mode,
                "input_type": input_type,
                "stage": stage,
                "mean_seconds": f"{mean:.6f}",
                "std_seconds": f"{std:.6f}",
                "sample_count": len(values),
            })


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark existing Repurpose.ai pipeline stages")
    parser.add_argument("--video", action="append", default=[], help="Video input; repeat 9 times for 3 samples at 1, 5, and 10 minutes")
    parser.add_argument("--text", action="append", default=[], help="Text input; repeat for text samples")
    parser.add_argument("--sequential-runs", type=int, default=3)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--output-dir", type=Path, default=BACKEND_DIR / "results")
    parser.add_argument("--generated-video-dir", type=Path, default=BACKEND_DIR / "results" / "benchmark_inputs")
    return parser


def resolve_inputs(args: argparse.Namespace) -> list[dict]:
    video_items = []

    if args.video:
        for index, path_text in enumerate(args.video, 1):
            path = Path(path_text).expanduser().resolve()
            duration = video_duration(path) if path.exists() else 0.0
            if not path.exists():
                video_items.append({
                    "input_id": f"missing_video_{index}", "input_type": "video_missing",
                    "path": path, "duration_seconds": 0.0,
                })
            else:
                if duration <= 90:
                    input_type = "video_1m"
                elif duration <= 360:
                    input_type = "video_5m"
                else:
                    input_type = "video_10m"
                video_items.append({
                    "input_id": path.stem,
                    "input_type": input_type,
                    "path": path,
                    "duration_seconds": duration,
                })
    else:
        discovered = discover_videos()
        source = discovered[0] if discovered else None
        if source:
            generated = generate_video_inputs(source, args.generated_video_dir)
            video_items.extend(generated)

        if not video_items:
            # Preserve a real failed benchmark row instead of inventing a sample.
            video_items.append({
                "input_id": "no_video_input_found",
                "input_type": "video_missing",
                "path": BACKEND_DIR / "uploads" / "samples" / "NOT_FOUND.mp4",
                "duration_seconds": None,
            })

    if args.text:
        text_items = []
        for index, text in enumerate(args.text, 1):
            text_items.append({
                "input_id": f"text_{index}", "input_type": f"text_{index}",
                "path": None, "text": text, "word_count": len(text.split()),
            })
    else:
        text_items = default_text_inputs()

    return video_items + text_items


def main() -> int:
    args = parse_args().parse_args()
    hardware = hardware_info()
    inputs = resolve_inputs(args)
    rows = []

    print(f"Hardware: CPU={hardware['cpu_model']}; GPU={hardware['gpu_model']}; RAM={hardware['ram_gb']} GB")

    for run_index in range(1, args.sequential_runs + 1):
        for item in inputs:
            try:
                row = execute_once(item, hardware, "sequential", run_index)
            except Exception as exc:
                row = {field: None for field in RAW_FIELDS}
                row.update({
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "run_mode": "sequential", "run_index": run_index,
                    "input_id": item["input_id"], "input_type": item["input_type"],
                    "provider_mode": settings.AI_PROVIDER_MODE,
                    "error": f"RUN_FAILED: {type(exc).__name__}: {exc}",
                })
            rows.append(row)

    concurrent_inputs = (inputs * ((args.concurrency + len(inputs) - 1) // len(inputs)))[:args.concurrency]
    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = {
            executor.submit(execute_once, item, hardware, "concurrent_5", index): (item, index)
            for index, item in enumerate(concurrent_inputs, 1)
        }
        for future in as_completed(futures):
            item, index = futures[future]
            try:
                row = future.result()
            except Exception as exc:
                row = {field: None for field in RAW_FIELDS}
                row.update({
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "run_mode": "concurrent_5", "run_index": index,
                    "input_id": item["input_id"], "input_type": item["input_type"],
                    "provider_mode": settings.AI_PROVIDER_MODE,
                    "error": f"RUN_FAILED: {type(exc).__name__}: {exc}",
                })
            rows.append(row)

    raw_path = args.output_dir / "benchmark_raw.csv"
    summary_path = args.output_dir / "benchmark_summary.csv"
    write_raw(raw_path, rows)
    write_summary(summary_path, rows)

    print(f"Raw rows: {raw_path}")
    print(f"Summary: {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
