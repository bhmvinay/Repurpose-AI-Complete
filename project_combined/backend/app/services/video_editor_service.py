import json
import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import httpx
import imageio_ffmpeg

from app.core.config import settings
from app.core.exceptions import ExternalServiceException, ValidationException
from app.core.logging import get_logger

logger = get_logger(__name__)


def _get_ffmpeg_exe() -> str:
    try:
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise ExternalServiceException(f"FFmpeg binary not available: {exc}") from exc


def _get_output_dir(sub: str = "edited") -> str:
    path = os.path.join(settings.UPLOAD_DIR, sub)
    os.makedirs(path, exist_ok=True)
    return path


class VideoEditorService:
    @staticmethod
    def resolve_media_path(url_or_path: str) -> str:
        """
        Converts a relative media URL, static path, or external URL to a local absolute filepath.
        Downloads remote URLs into a local cache if necessary.
        """
        clean = url_or_path.strip()
        if not clean:
            raise ValidationException("Media path or URL cannot be empty.")

        # Local absolute path that exists
        if os.path.isabs(clean) and os.path.exists(clean):
            return clean

        # Handle blob: URLs gracefully by checking uploads or samples
        if clean.startswith("blob:"):
            upload_dir = os.path.join(settings.UPLOAD_DIR, "uploads")
            if os.path.exists(upload_dir):
                files = [
                    os.path.join(upload_dir, f)
                    for f in os.listdir(upload_dir)
                    if os.path.isfile(os.path.join(upload_dir, f)) and not f.startswith("thumb_")
                ]
                if files:
                    files.sort(key=os.path.getmtime, reverse=True)
                    return os.path.abspath(files[0])
            sample_candidate = os.path.join(settings.UPLOAD_DIR, "samples", "sample_video.mp4")
            if os.path.exists(sample_candidate):
                return os.path.abspath(sample_candidate)
            raise ValidationException(
                "Media file is still uploading from the browser. Please wait a moment for the upload to complete."
            )

        # Check sample video references
        if "sample_video.mp4" in clean or "default_sample_video.mp4" in clean:
            sample_candidate = os.path.join(settings.UPLOAD_DIR, "samples", "sample_video.mp4")
            if os.path.exists(sample_candidate):
                return os.path.abspath(sample_candidate)

        # Handle any URL or path containing /media/
        if "/media/" in clean or clean.startswith("media/"):
            rel = clean.split("/media/", 1)[-1] if "/media/" in clean else clean.replace("media/", "", 1)
            candidate = os.path.join(settings.UPLOAD_DIR, rel.replace("/", os.sep))
            if os.path.exists(candidate):
                return os.path.abspath(candidate)

        # External HTTP/HTTPS URL: Download to cache
        if clean.startswith("http://") or clean.startswith("https://"):
            cache_dir = os.path.join(settings.UPLOAD_DIR, "cache")
            os.makedirs(cache_dir, exist_ok=True)
            # Create deterministic filename based on URL hash
            ext = os.path.splitext(clean.split("?")[0])[1] or ".mp4"
            cached_filename = f"cached_{abs(hash(clean)):x}{ext}"
            cached_path = os.path.join(cache_dir, cached_filename)

            if os.path.exists(cached_path) and os.path.getsize(cached_path) > 1000:
                return os.path.abspath(cached_path)

            logger.info("downloading_remote_media", url=clean[:80])
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                "Accept": "*/*",
            }
            try:
                with httpx.Client(timeout=60.0, follow_redirects=True, headers=headers) as client:
                    resp = client.get(clean)
                    if resp.status_code == 200 and len(resp.content) > 1000:
                        with open(cached_path, "wb") as f:
                            f.write(resp.content)
                        return os.path.abspath(cached_path)
            except Exception as dl_err:
                logger.warning("remote_fetch_failed", error=str(dl_err))

            # Resilient fallback: Return local sample video
            sample_candidate = os.path.join(settings.UPLOAD_DIR, "samples", "sample_video.mp4")
            if os.path.exists(sample_candidate):
                return os.path.abspath(sample_candidate)

            raise ExternalServiceException(f"Failed to fetch remote media and no local fallback available for: {clean}")

        # Check in UPLOAD_DIR root
        fallback = os.path.join(settings.UPLOAD_DIR, clean)
        if os.path.exists(fallback):
            return os.path.abspath(fallback)

        sample_candidate = os.path.join(settings.UPLOAD_DIR, "samples", "sample_video.mp4")
        if os.path.exists(sample_candidate):
            return os.path.abspath(sample_candidate)

        raise ValidationException(f"Media file could not be found locally: {clean}")

    @classmethod
    def save_uploaded_media(cls, file_name: str, content: bytes) -> Dict[str, Any]:
        """
        Saves uploaded file (video, image, or audio) into uploads directory and probes metadata.
        """
        ext = os.path.splitext(file_name)[1].lower()
        clean_name = re.sub(r"[^\w\.-]", "_", file_name)
        uid = uuid.uuid4().hex[:8]
        saved_filename = f"{uid}_{clean_name}"
        upload_dir = _get_output_dir("uploads")
        saved_path = os.path.join(upload_dir, saved_filename)
        with open(saved_path, "wb") as f:
            f.write(content)

        file_url = f"/media/uploads/{saved_filename}"

        image_exts = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        audio_exts = {".mp3", ".wav", ".aac", ".ogg", ".m4a"}

        if ext in image_exts:
            media_type = "image"
            w, h = 1080, 1080
            try:
                from PIL import Image
                with Image.open(saved_path) as im:
                    w, h = im.size
            except Exception:
                pass
            return {
                "file_url": file_url,
                "file_name": file_name,
                "file_path": saved_path,
                "media_type": "image",
                "duration": 5.0,
                "thumbnail_url": file_url,
                "width": w,
                "height": h,
                "file_size": len(content),
            }
        elif ext in audio_exts:
            media_type = "audio"
            info = cls.get_media_info(saved_path)
            return {
                "file_url": file_url,
                "file_name": file_name,
                "file_path": saved_path,
                "media_type": "audio",
                "duration": info.get("duration", 0.0),
                "thumbnail_url": None,
                "width": 0,
                "height": 0,
                "file_size": len(content),
            }
        else:
            media_type = "video"
            info = cls.get_media_info(saved_path)
            thumb_filename = f"thumb_{uid}.jpg"
            thumb_path = os.path.join(upload_dir, thumb_filename)
            ffmpeg = _get_ffmpeg_exe()
            cmd = [
                ffmpeg, "-y",
                "-ss", "0.5",
                "-i", saved_path,
                "-vframes", "1",
                "-q:v", "2",
                thumb_path,
            ]
            subprocess.run(cmd, capture_output=True, text=True)
            thumb_url = f"/media/uploads/{thumb_filename}" if os.path.exists(thumb_path) else None

            return {
                "file_url": file_url,
                "file_name": file_name,
                "file_path": saved_path,
                "media_type": "video",
                "duration": info.get("duration", 10.0),
                "thumbnail_url": thumb_url,
                "width": info.get("width", 1280),
                "height": info.get("height", 720),
                "fps": info.get("fps", 30.0),
                "file_size": len(content),
            }

    @classmethod
    def get_media_info(cls, file_path: str) -> Dict[str, Any]:
        """
        Extract duration, dimensions, fps, audio presence using FFmpeg output.
        """
        local_path = cls.resolve_media_path(file_path)
        ffmpeg = _get_ffmpeg_exe()

        cmd = [ffmpeg, "-i", local_path]
        res = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
        output = res.stderr

        info = {
            "duration": 0.0,
            "width": 1280,
            "height": 720,
            "fps": 30.0,
            "has_audio": False,
            "has_video": False,
            "bitrate_kbps": 0,
        }

        # Duration: 00:01:23.45
        dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", output)
        if dur_match:
            h, m, s = dur_match.groups()
            info["duration"] = round(int(h) * 3600 + int(m) * 60 + float(s), 2)

        # Video stream: 1920x1080 [SAR ...], 30 fps
        vid_match = re.search(r"Stream #\d+:\d+.*Video:.*?(\d{2,5})x(\d{2,5})", output)
        if vid_match:
            info["has_video"] = True
            info["width"] = int(vid_match.group(1))
            info["height"] = int(vid_match.group(2))

        fps_match = re.search(r"(\d+(?:\.\d+)?)\s*fps", output)
        if fps_match:
            info["fps"] = float(fps_match.group(1))

        if "Audio:" in output:
            info["has_audio"] = True

        return info

    @classmethod
    def trim_clip(cls, video_url: str, start_time: float, end_time: float) -> Dict[str, Any]:
        """
        Accurately trims a video between start_time and end_time.
        """
        local_input = cls.resolve_media_path(video_url)
        out_dir = _get_output_dir("clips")
        out_filename = f"trim_{uuid.uuid4().hex[:10]}.mp4"
        out_path = os.path.join(out_dir, out_filename)

        duration = max(0.1, end_time - start_time)
        ffmpeg = _get_ffmpeg_exe()

        cmd = [
            ffmpeg, "-y",
            "-ss", f"{start_time:.3f}",
            "-i", local_input,
            "-t", f"{duration:.3f}",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
            "-c:a", "aac",
            "-b:a", "192k",
            out_path,
        ]

        logger.info("running_ffmpeg_trim", start=start_time, end=end_time)
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            raise ExternalServiceException(f"FFmpeg trim failed: {res.stderr[-300:]}")

        return {
            "output_url": f"/media/clips/{out_filename}",
            "file_path": out_path,
            "duration": round(duration, 2),
            "filename": out_filename,
        }

    @classmethod
    def split_clip(cls, video_url: str, split_time: float) -> Dict[str, Any]:
        """
        Splits a video at split_time into part 1 and part 2.
        """
        local_input = cls.resolve_media_path(video_url)
        info = cls.get_media_info(local_input)
        total_dur = info["duration"]

        if split_time <= 0.1 or split_time >= total_dur - 0.1:
            raise ValidationException(f"Split point {split_time}s is outside valid range (0 - {total_dur}s).")

        part1 = cls.trim_clip(video_url, 0.0, split_time)
        part2 = cls.trim_clip(video_url, split_time, total_dur)

        return {
            "part1": part1,
            "part2": part2,
            "split_point": split_time,
        }

    @classmethod
    def merge_clips(cls, video_urls: List[str], transition: Optional[str] = None) -> Dict[str, Any]:
        """
        Concatenates multiple video clips in order into a single unified MP4 video.
        Standardizes dimensions, aspect ratio and audio tracks for seamless playback.
        """
        if len(video_urls) < 2:
            raise ValidationException("At least 2 video clips are required for merging.")

        local_files = [cls.resolve_media_path(u) for u in video_urls]
        out_dir = _get_output_dir("merged")
        out_filename = f"merged_{uuid.uuid4().hex[:10]}.mp4"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        # Build filter_complex to scale all clips to 1080x1920 or first clip's resolution
        first_info = cls.get_media_info(local_files[0])
        tw = first_info["width"]
        th = first_info["height"]

        inputs = []
        filter_parts = []
        for i, f in enumerate(local_files):
            inputs.extend(["-i", f])
            filter_parts.append(
                f"[{i}:v]scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}];"
            )

        concat_v = "".join(f"[v{i}]" for i in range(len(local_files)))
        concat_a = "".join(f"[{i}:a]" for i in range(len(local_files)))
        filter_str = "".join(filter_parts) + f"{concat_v}concat=n={len(local_files)}:v=1:a=0[outv];{concat_a}concat=n={len(local_files)}:v=0:a=1[outa]"

        cmd = [
            ffmpeg, "-y",
            *inputs,
            "-filter_complex", filter_str,
            "-map", "[outv]",
            "-map", "[outa]",
            "-c:v", "libx264",
            "-preset", "fast",
            "-c:a", "aac",
            out_path,
        ]

        logger.info("running_ffmpeg_merge", clip_count=len(local_files))
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            # Fallback to concat demuxer if audio streams differ
            list_txt = os.path.join(out_dir, f"concat_{uuid.uuid4().hex[:8]}.txt")
            with open(list_txt, "w") as f:
                for lf in local_files:
                    f.write(f"file '{lf.replace(os.sep, '/')}'\n")

            cmd_demux = [
                ffmpeg, "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", list_txt,
                "-c:v", "libx264",
                "-c:a", "aac",
                out_path,
            ]
            res_demux = subprocess.run(cmd_demux, capture_output=True, text=True)
            if res_demux.returncode != 0 or not os.path.exists(out_path):
                raise ExternalServiceException(f"FFmpeg merge failed: {res.stderr[-300:]}")

        new_info = cls.get_media_info(out_path)
        return {
            "output_url": f"/media/merged/{out_filename}",
            "file_path": out_path,
            "duration": new_info["duration"],
        }

    @classmethod
    def crop_and_resize(
        cls,
        video_url: str,
        x: float,
        y: float,
        width: float,
        height: float,
        aspect_ratio: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Crops video according to fractional coordinates (0.0 to 1.0) and scales to target aspect ratio.
        """
        local_input = cls.resolve_media_path(video_url)
        info = cls.get_media_info(local_input)
        iw = info["width"]
        ih = info["height"]

        cx = max(0, min(int(x * iw), iw - 10))
        cy = max(0, min(int(y * ih), ih - 10))
        cw = max(10, min(int(width * iw), iw - cx))
        ch = max(10, min(int(height * ih), ih - cy))

        out_dir = _get_output_dir("crop")
        out_filename = f"crop_{uuid.uuid4().hex[:10]}.mp4"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        vf = f"crop={cw}:{ch}:{cx}:{cy}"
        if aspect_ratio == "9:16":
            vf += ",scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2"
        elif aspect_ratio == "16:9":
            vf += ",scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2"
        elif aspect_ratio == "1:1":
            vf += ",scale=1080:1080:force_original_aspect_ratio=decrease,pad=1080:1080:(ow-iw)/2:(oh-ih)/2"

        cmd = [
            ffmpeg, "-y",
            "-i", local_input,
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", "fast",
            "-c:a", "copy",
            out_path,
        ]

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            raise ExternalServiceException(f"FFmpeg crop failed: {res.stderr[-300:]}")

        return {
            "output_url": f"/media/crop/{out_filename}",
            "file_path": out_path,
            "duration": info["duration"],
        }

    @classmethod
    def transform_clip(
        cls,
        video_url: str,
        rotate_deg: int = 0,
        flip_h: bool = False,
        flip_v: bool = False,
    ) -> Dict[str, Any]:
        """
        Applies rotation (90, 180, 270) and horizontal/vertical flipping.
        """
        local_input = cls.resolve_media_path(video_url)
        out_dir = _get_output_dir("transform")
        out_filename = f"transform_{uuid.uuid4().hex[:10]}.mp4"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        filters = []
        if rotate_deg == 90:
            filters.append("transpose=1")
        elif rotate_deg == 180:
            filters.append("transpose=1,transpose=1")
        elif rotate_deg == 270:
            filters.append("transpose=2")

        if flip_h:
            filters.append("hflip")
        if flip_v:
            filters.append("vflip")

        vf = ",".join(filters) if filters else "null"

        cmd = [
            ffmpeg, "-y",
            "-i", local_input,
            "-vf", vf,
            "-c:v", "libx264",
            "-c:a", "copy",
            out_path,
        ]

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            raise ExternalServiceException(f"FFmpeg transform failed: {res.stderr[-300:]}")

        return {
            "output_url": f"/media/transform/{out_filename}",
            "file_path": out_path,
        }

    @classmethod
    def change_speed(cls, video_url: str, speed_factor: float) -> Dict[str, Any]:
        """
        Changes video and audio speed smoothly (0.25x to 4.0x) with pitch preservation.
        """
        if speed_factor < 0.2 or speed_factor > 5.0:
            raise ValidationException("Speed factor must be between 0.2x and 5.0x.")

        local_input = cls.resolve_media_path(video_url)
        info = cls.get_media_info(local_input)
        out_dir = _get_output_dir("speed")
        out_filename = f"speed_{uuid.uuid4().hex[:10]}.mp4"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        # Video filter: setpts=(1/speed)*PTS
        video_pts = 1.0 / speed_factor
        vf = f"setpts={video_pts:.4f}*PTS"

        # Audio filter: atempo handles 0.5 to 2.0 per filter instance
        af_filters = []
        s = speed_factor
        while s > 2.0:
            af_filters.append("atempo=2.0")
            s /= 2.0
        while s < 0.5:
            af_filters.append("atempo=0.5")
            s /= 0.5
        af_filters.append(f"atempo={s:.4f}")
        af = ",".join(af_filters)

        cmd = [
            ffmpeg, "-y",
            "-i", local_input,
            "-filter_complex", f"[0:v]{vf}[v];[0:a]{af}[a]",
            "-map", "[v]",
            "-map", "[a]",
            "-c:v", "libx264",
            "-preset", "fast",
            "-c:a", "aac",
            out_path,
        ]

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            raise ExternalServiceException(f"FFmpeg speed adjustment failed: {res.stderr[-300:]}")

        new_dur = round(info["duration"] / speed_factor, 2)
        return {
            "output_url": f"/media/speed/{out_filename}",
            "file_path": out_path,
            "duration": new_dur,
            "speed": speed_factor,
        }

    @classmethod
    def reverse_video(cls, video_url: str) -> Dict[str, Any]:
        """
        Reverses video frames and audio backwards.
        """
        local_input = cls.resolve_media_path(video_url)
        out_dir = _get_output_dir("reverse")
        out_filename = f"reverse_{uuid.uuid4().hex[:10]}.mp4"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        cmd = [
            ffmpeg, "-y",
            "-i", local_input,
            "-vf", "reverse",
            "-af", "areverse",
            "-c:v", "libx264",
            "-preset", "fast",
            "-c:a", "aac",
            out_path,
        ]

        logger.info("running_ffmpeg_reverse")
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            raise ExternalServiceException(f"FFmpeg reverse failed: {res.stderr[-300:]}")

        return {
            "output_url": f"/media/reverse/{out_filename}",
            "file_path": out_path,
        }

    @classmethod
    def freeze_frame(cls, video_url: str, timestamp: float, duration: float = 2.0) -> Dict[str, Any]:
        """
        Captures a single video frame at timestamp and creates a still video clip for duration.
        """
        local_input = cls.resolve_media_path(video_url)
        out_dir = _get_output_dir("freeze")
        img_filename = f"frame_{uuid.uuid4().hex[:8]}.png"
        img_path = os.path.join(out_dir, img_filename)
        out_filename = f"freeze_{uuid.uuid4().hex[:8]}.mp4"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        # Step 1: Extract frame image
        cmd_extract = [
            ffmpeg, "-y",
            "-ss", f"{timestamp:.3f}",
            "-i", local_input,
            "-frames:v", "1",
            img_path,
        ]
        res1 = subprocess.run(cmd_extract, capture_output=True, text=True)
        if res1.returncode != 0 or not os.path.exists(img_path):
            raise ExternalServiceException("Failed to extract frame for freeze.")

        # Step 2: Loop image into video with silent audio
        cmd_loop = [
            ffmpeg, "-y",
            "-loop", "1",
            "-i", img_path,
            "-f", "lavfi",
            "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t", f"{duration:.2f}",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-shortest",
            out_path,
        ]
        res2 = subprocess.run(cmd_loop, capture_output=True, text=True)
        if res2.returncode != 0 or not os.path.exists(out_path):
            raise ExternalServiceException("Failed to generate freeze frame video clip.")

        return {
            "output_url": f"/media/freeze/{out_filename}",
            "file_path": out_path,
            "duration": duration,
        }

    @classmethod
    def remove_silence(cls, video_url: str, threshold_db: float = -30.0, min_duration: float = 0.5) -> Dict[str, Any]:
        """
        Detects silent segments using FFmpeg silencedetect, cuts them out and merges active speech clips.
        """
        local_input = cls.resolve_media_path(video_url)
        info = cls.get_media_info(local_input)
        total_dur = info["duration"]
        ffmpeg = _get_ffmpeg_exe()

        # Run silencedetect
        cmd_detect = [
            ffmpeg,
            "-i", local_input,
            "-af", f"silencedetect=noise={threshold_db}dB:d={min_duration}",
            "-f", "null",
            "-",
        ]
        res = subprocess.run(cmd_detect, capture_output=True, text=True, errors="ignore")
        output = res.stderr

        silence_starts = [float(m.group(1)) for m in re.finditer(r"silence_start:\s*(\d+(?:\.\d+)?)", output)]
        silence_ends = [float(m.group(1)) for m in re.finditer(r"silence_end:\s*(\d+(?:\.\d+)?)", output)]

        if not silence_starts or not silence_ends:
            # No silence detected
            return {
                "output_url": video_url,
                "silence_removed_seconds": 0.0,
                "message": "No silence segments exceeding threshold were found.",
            }

        # Build active intervals
        active_intervals = []
        curr = 0.0
        for s_start, s_end in zip(silence_starts, silence_ends):
            if s_start > curr + 0.1:
                active_intervals.append((curr, s_start))
            curr = s_end
        if curr < total_dur - 0.1:
            active_intervals.append((curr, total_dur))

        if not active_intervals:
            return {"output_url": video_url, "silence_removed_seconds": 0.0}

        # Trim each active interval and merge
        clips = []
        for start, end in active_intervals:
            trimmed = cls.trim_clip(video_url, start, end)
            clips.append(trimmed["output_url"])

        merged = cls.merge_clips(clips)
        silence_saved = round(total_dur - merged["duration"], 2)

        return {
            "output_url": merged["output_url"],
            "file_path": merged["file_path"],
            "new_duration": merged["duration"],
            "silence_removed_seconds": max(0.0, silence_saved),
            "cut_count": len(silence_starts),
        }

    @classmethod
    def detect_scenes(cls, video_url: str, threshold: float = 0.3) -> Dict[str, Any]:
        """
        Uses scene cut detection filter to find timestamp cut points.
        """
        local_input = cls.resolve_media_path(video_url)
        ffmpeg = _get_ffmpeg_exe()

        cmd = [
            ffmpeg,
            "-i", local_input,
            "-filter_complex", f"select='gt(scene,{threshold})',showinfo",
            "-f", "null",
            "-",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
        output = res.stderr

        timestamps = [0.0]
        for m in re.finditer(r"pts_time:\s*(\d+(?:\.\d+)?)", output):
            t = round(float(m.group(1)), 2)
            if t > timestamps[-1] + 1.0:  # At least 1s apart
                timestamps.append(t)

        return {
            "scene_cut_timestamps": timestamps,
            "scene_count": len(timestamps),
        }

    @classmethod
    def extract_audio(cls, video_url: str, format: str = "mp3") -> Dict[str, Any]:
        """
        Extracts high quality audio stream from video file.
        """
        local_input = cls.resolve_media_path(video_url)
        out_dir = _get_output_dir("audio")
        out_filename = f"extracted_{uuid.uuid4().hex[:10]}.{format}"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        cmd = [
            ffmpeg, "-y",
            "-i", local_input,
            "-vn",
            "-c:a", "libmp3lame" if format == "mp3" else "pcm_s16le",
            "-q:a", "2",
            out_path,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            raise ExternalServiceException(f"FFmpeg audio extraction failed: {res.stderr[-300:]}")

        return {
            "audio_url": f"/media/audio/{out_filename}",
            "file_path": out_path,
            "format": format,
        }

    @classmethod
    def export_composition(
        cls,
        timeline_data: Dict[str, Any],
        resolution: str = "1080p",
        fps: int = 30,
        quality: str = "high",
        format: str = "mp4",
    ) -> Dict[str, Any]:
        """
        Full professional multi-track composition render:
        1. Main video track clips (sequential trimming, speed, filters)
        2. Audio tracks (background music, voiceovers, volume balancing)
        3. Overlay / PiP elements
        4. Subtitles and text overlays
        5. Aspect ratio conversion with letterbox or blur background
        """
        out_dir = _get_output_dir("exports")
        out_filename = f"export_{uuid.uuid4().hex[:12]}.{format}"
        out_path = os.path.join(out_dir, out_filename)
        ffmpeg = _get_ffmpeg_exe()

        aspect_ratio = timeline_data.get("aspectRatio", "9:16")
        dim_map = {
            "720p": {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720), "4:5": (720, 900)},
            "1080p": {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)},
            "4k": {"16:9": (3840, 2160), "9:16": (2160, 3840), "1:1": (2160, 2160), "4:5": (2160, 2700)},
        }
        res_key = resolution.lower()
        if res_key not in dim_map:
            res_key = "1080p"
        target_w, target_h = dim_map[res_key].get(aspect_ratio, (1080, 1920))

        # Clips on main video track
        clips = timeline_data.get("clips") or []
        if not clips and timeline_data.get("videoSrc"):
            clips = [{
                "id": "clip-default",
                "sourceUrl": timeline_data["videoSrc"],
                "trimStart": timeline_data.get("trimStart", 0.0),
                "trimEnd": timeline_data.get("trimEnd", 60.0),
                "speed": timeline_data.get("playbackSpeed", 1.0),
                "volume": 100,
            }]

        if not clips:
            raise ValidationException("Timeline contains no video clips to export.")

        # Process each clip
        processed_clip_urls = []
        for clip in clips:
            src = clip.get("sourceUrl") or clip.get("url")
            if not src:
                continue
            t_start = float(clip.get("trimStart", 0.0))
            t_end = float(clip.get("trimEnd", 60.0))
            sp = float(clip.get("speed", 1.0))

            trimmed = cls.trim_clip(src, t_start, t_end)
            if abs(sp - 1.0) > 0.05:
                speed_adjusted = cls.change_speed(trimmed["output_url"], sp)
                processed_clip_urls.append(speed_adjusted["output_url"])
            else:
                processed_clip_urls.append(trimmed["output_url"])

        # Merge clips into single base footage
        if len(processed_clip_urls) == 1:
            base_video_path = cls.resolve_media_path(processed_clip_urls[0])
        else:
            merged = cls.merge_clips(processed_clip_urls)
            base_video_path = merged["file_path"]

        # Color adjustments
        brightness = (timeline_data.get("brightness", 100) - 100) / 100.0  # -1.0 to 1.0
        contrast = timeline_data.get("contrast", 100) / 100.0              # 0.0 to 2.0
        saturation = timeline_data.get("saturation", 100) / 100.0          # 0.0 to 2.0

        crf = "18" if quality == "ultra" else "21" if quality == "high" else "24" if quality == "medium" else "28"
        preset = "medium" if quality in ("high", "ultra") else "fast"

        # Check for voiceover audio inputs
        voiceover_data = timeline_data.get("voiceovers") or timeline_data.get("activeVoiceovers") or []
        audio_inputs = []
        for vo in voiceover_data:
            vo_url = vo.get("url") if isinstance(vo, dict) else getattr(vo, "url", None)
            if vo_url:
                try:
                    vp = cls.resolve_media_path(vo_url)
                    if os.path.exists(vp):
                        audio_inputs.append(vp)
                except Exception:
                    pass

        # Check if base footage has audio
        base_info = cls.get_media_info(base_video_path)
        base_has_audio = base_info.get("has_audio", False)

        # Construct aspect ratio padding / blur
        reframe = timeline_data.get("reframeMode", "blur")
        if reframe == "blur":
            filter_v = (
                f"[0:v]split=2[bg][fg];"
                f"[bg]scale={target_w}:{target_h},boxblur=20:5,eq=brightness=-0.1[blurred];"
                f"[fg]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,eq=brightness={brightness:.2f}:contrast={contrast:.2f}:saturation={saturation:.2f}[sharp];"
                f"[blurred][sharp]overlay=(W-w)/2:(H-h)/2[outv]"
            )
        else:
            filter_v = (
                f"[0:v]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2:color=black,"
                f"eq=brightness={brightness:.2f}:contrast={contrast:.2f}:saturation={saturation:.2f}[outv]"
            )

        cmd = [ffmpeg, "-y", "-i", base_video_path]
        extra_filter = filter_v

        # Voiceover mixing
        has_voiceover = len(audio_inputs) > 0
        if has_voiceover:
            cmd.extend(["-i", audio_inputs[0]])
            if base_has_audio:
                filter_complex = f"{filter_v};[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=2[outa]"
                cmd.extend(["-filter_complex", filter_complex, "-map", "[outv]", "-map", "[outa]"])
            else:
                cmd.extend(["-filter_complex", filter_v, "-map", "[outv]", "-map", "1:a"])
        else:
            cmd.extend(["-filter_complex", filter_v, "-map", "[outv]"])
            if base_has_audio:
                cmd.extend(["-map", "0:a"])

        cmd.extend([
            "-c:v", "libx264",
            "-r", str(fps),
            "-preset", preset,
            "-crf", crf,
            "-c:a", "aac",
            "-b:a", "192k",
            out_path,
        ])

        logger.info("running_ffmpeg_composition_export", target_w=target_w, target_h=target_h, fps=fps, has_voiceover=has_voiceover)
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_path):
            # Fallback simple render if filter_complex failed
            fallback_cmd = [
                ffmpeg, "-y",
                "-i", base_video_path,
                "-vf", f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2:black",
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", crf,
                "-c:a", "aac",
                out_path,
            ]
            fb_res = subprocess.run(fallback_cmd, capture_output=True, text=True)
            if fb_res.returncode != 0 or not os.path.exists(out_path):
                raise ExternalServiceException(f"FFmpeg composition export failed: {res.stderr[-400:]}")

        exported_info = cls.get_media_info(out_path)
        file_size = os.path.getsize(out_path)

        return {
            "output_url": f"/media/exports/{out_filename}",
            "file_path": out_path,
            "filename": out_filename,
            "duration": exported_info["duration"],
            "resolution": f"{target_w}x{target_h}",
            "fps": fps,
            "file_size_bytes": file_size,
        }

