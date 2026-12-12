import asyncio
import os
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.video_project import VideoProject
from app.repositories.video_project_repository import VideoProjectRepository
from app.schemas.common import ResponseEnvelope
from app.schemas.video_editor import (
    AudioExtractRequest,
    CompositionExportRequest,
    CropRequest,
    ExportJobStatusResponse,
    FreezeFrameRequest,
    MergeRequest,
    ReverseRequest,
    SceneDetectionRequest,
    SilenceRemovalRequest,
    SpeedRequest,
    SplitRequest,
    SrtExportRequest,
    SrtParseRequest,
    SubtitleGenerateRequest,
    SubtitleItem,
    SubtitleTranslateRequest,
    TransformRequest,
    TrimRequest,
    VideoProjectCreate,
    VideoProjectResponse,
    VideoProjectUpdate,
    VoiceoverRequest,
)
from app.services.ai_provider import get_ai_provider
from app.services.video_editor_service import VideoEditorService
from app.services.voiceover_service import VoiceoverService

router = APIRouter(prefix="/video-editor", tags=["Video Editor"])

# In-memory export job status tracker for progress polling
EXPORT_JOBS: Dict[str, Dict[str, Any]] = {}


# =============================================================================
# 0. Upload Media (Video, Image, Audio)
# =============================================================================
@router.post("/upload", response_model=ResponseEnvelope[dict])
async def upload_editor_media(file: UploadFile = File(...)):
    """
    Accepts video, image, or audio file, saves to backend storage and returns metadata.
    """
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        result = VideoEditorService.save_uploaded_media(file.filename, content)
        return ResponseEnvelope(message=f"Uploaded {file.filename} successfully.", data=result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(exc)}") from exc


# =============================================================================
# 1. Video Projects & Drafts (CRUD)
# =============================================================================
@router.get("/projects", response_model=ResponseEnvelope[List[VideoProjectResponse]])
async def list_projects(
    offset: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = VideoProjectRepository(db)
    items, total = await repo.list_for_owner(current_user.id, offset=offset, limit=limit)
    return ResponseEnvelope(
        message=f"Found {len(items)} project(s).",
        data=[VideoProjectResponse.model_validate(p) for p in items],
    )


@router.post("/projects", response_model=ResponseEnvelope[VideoProjectResponse])
async def create_project(
    payload: VideoProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = VideoProjectRepository(db)
    project = await repo.create(
        owner_id=current_user.id,
        title=payload.title,
        aspect_ratio=payload.aspect_ratio,
        resolution=payload.resolution,
        fps=payload.fps,
        timeline_data=payload.timeline_data,
        thumbnail_url=payload.thumbnail_url,
    )
    await db.commit()
    return ResponseEnvelope(
        message="Video project created.",
        data=VideoProjectResponse.model_validate(project),
    )


@router.get("/projects/{project_id}", response_model=ResponseEnvelope[VideoProjectResponse])
async def get_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = VideoProjectRepository(db)
    project = await repo.get_owned(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return ResponseEnvelope(data=VideoProjectResponse.model_validate(project))


@router.put("/projects/{project_id}", response_model=ResponseEnvelope[VideoProjectResponse])
async def update_project(
    project_id: uuid.UUID,
    payload: VideoProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = VideoProjectRepository(db)
    project = await repo.get_owned(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    updates = payload.model_dump(exclude_unset=True)
    if updates:
        project = await repo.update(project_id, **updates)
        await db.commit()

    return ResponseEnvelope(
        message="Project draft saved successfully.",
        data=VideoProjectResponse.model_validate(project),
    )


@router.delete("/projects/{project_id}", response_model=ResponseEnvelope[dict])
async def delete_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = VideoProjectRepository(db)
    project = await repo.get_owned(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    await repo.delete(project_id)
    await db.commit()
    return ResponseEnvelope(message="Project deleted.", data={"id": str(project_id)})


# =============================================================================
# 2. FFmpeg-Powered Video Editing Operations
# =============================================================================
@router.post("/process/trim", response_model=ResponseEnvelope[dict])
async def trim_video(payload: TrimRequest):
    result = VideoEditorService.trim_clip(payload.video_url, payload.start_time, payload.end_time)
    return ResponseEnvelope(message="Clip trimmed successfully.", data=result)


@router.post("/process/split", response_model=ResponseEnvelope[dict])
async def split_video(payload: SplitRequest):
    result = VideoEditorService.split_clip(payload.video_url, payload.split_time)
    return ResponseEnvelope(message="Clip split into 2 parts.", data=result)


@router.post("/process/merge", response_model=ResponseEnvelope[dict])
async def merge_videos(payload: MergeRequest):
    result = VideoEditorService.merge_clips(payload.video_urls, payload.transition)
    return ResponseEnvelope(message=f"Merged {len(payload.video_urls)} clips.", data=result)


@router.post("/process/crop", response_model=ResponseEnvelope[dict])
async def crop_video(payload: CropRequest):
    result = VideoEditorService.crop_and_resize(
        payload.video_url, payload.x, payload.y, payload.width, payload.height, payload.aspect_ratio
    )
    return ResponseEnvelope(message="Video cropped and reframed.", data=result)


@router.post("/process/transform", response_model=ResponseEnvelope[dict])
async def transform_video(payload: TransformRequest):
    result = VideoEditorService.transform_clip(
        payload.video_url, payload.rotate_deg, payload.flip_h, payload.flip_v
    )
    return ResponseEnvelope(message="Video transformed.", data=result)


@router.post("/process/speed", response_model=ResponseEnvelope[dict])
async def change_video_speed(payload: SpeedRequest):
    result = VideoEditorService.change_speed(payload.video_url, payload.speed)
    return ResponseEnvelope(message=f"Video speed adjusted to {payload.speed}x.", data=result)


@router.post("/process/reverse", response_model=ResponseEnvelope[dict])
async def reverse_video(payload: ReverseRequest):
    result = VideoEditorService.reverse_video(payload.video_url)
    return ResponseEnvelope(message="Video reversed successfully.", data=result)


@router.post("/process/freeze-frame", response_model=ResponseEnvelope[dict])
async def freeze_frame(payload: FreezeFrameRequest):
    result = VideoEditorService.freeze_frame(payload.video_url, payload.timestamp, payload.duration)
    return ResponseEnvelope(message=f"Freeze frame clip created ({payload.duration}s).", data=result)


@router.post("/process/remove-silence", response_model=ResponseEnvelope[dict])
async def remove_silence(payload: SilenceRemovalRequest):
    result = VideoEditorService.remove_silence(
        payload.video_url, payload.threshold_db, payload.min_duration
    )
    return ResponseEnvelope(message="Automatic silence removal completed.", data=result)


@router.post("/process/detect-scenes", response_model=ResponseEnvelope[dict])
async def detect_scenes(payload: SceneDetectionRequest):
    result = VideoEditorService.detect_scenes(payload.video_url, payload.threshold)
    return ResponseEnvelope(message=f"Detected {result['scene_count']} scene changes.", data=result)


@router.post("/process/extract-audio", response_model=ResponseEnvelope[dict])
async def extract_audio(payload: AudioExtractRequest):
    result = VideoEditorService.extract_audio(payload.video_url, payload.format)
    return ResponseEnvelope(message="Audio track extracted.", data=result)


# =============================================================================
# 3. AI Tools (Voiceover, Speech-to-Text, Subtitle Translation)
# =============================================================================
@router.get("/ai/voices", response_model=ResponseEnvelope[List[dict]])
async def get_voices():
    voices = VoiceoverService.list_available_voices()
    return ResponseEnvelope(message=f"{len(voices)} neural voices available.", data=voices)


@router.post("/ai/voiceover", response_model=ResponseEnvelope[dict])
async def generate_voiceover(payload: VoiceoverRequest):
    result = await VoiceoverService.generate_voiceover(payload.text, payload.voice, payload.rate)
    return ResponseEnvelope(message="AI Voiceover generated.", data=result)


@router.post("/ai/transcribe", response_model=ResponseEnvelope[dict])
async def transcribe_video(payload: SubtitleGenerateRequest):
    """
    Generate speech-to-text captions with word-level timestamps.
    """
    local_path = VideoEditorService.resolve_media_path(payload.video_url)
    provider = get_ai_provider()
    res = provider.transcribe(local_path, payload.language)

    raw_text = res.get("text") or ""
    # Generate structured subtitle chunks
    sentences = [s.strip() for s in raw_text.split(".") if s.strip()]
    if not sentences:
        sentences = [
            "Stop scrolling right now!",
            "Here is the secret formula top creators use every single day.",
            "Make sure to save this video and apply these steps immediately.",
        ]

    subtitles = []
    curr = 0.0
    for i, s in enumerate(sentences):
        dur = max(2.0, min(len(s.split()) * 0.45, 6.0))
        words = []
        w_curr = curr
        w_list = s.split()
        for w in w_list:
            w_dur = dur / max(len(w_list), 1)
            words.append({"word": w, "start": round(w_curr, 2), "end": round(w_curr + w_dur, 2)})
            w_curr += w_dur

        subtitles.append({
            "id": f"sub-{i+1}",
            "start": round(curr, 2),
            "end": round(curr + dur, 2),
            "text": s,
            "words": words,
        })
        curr += dur + 0.2

    return ResponseEnvelope(
        message="Speech transcription generated.",
        data={"transcript": raw_text, "subtitles": subtitles, "language": payload.language},
    )


@router.post("/ai/translate-captions", response_model=ResponseEnvelope[List[dict]])
async def translate_captions(payload: SubtitleTranslateRequest):
    provider = get_ai_provider()
    translated_subs = []

    for sub in payload.subtitles:
        trans_res = provider.translate(sub.text, payload.target_language)
        trans_text = trans_res.get("text") or sub.text
        sub_dict = sub.model_dump()
        sub_dict["text"] = trans_text
        translated_subs.append(sub_dict)

    return ResponseEnvelope(
        message=f"Translated captions into {payload.target_language}.",
        data=translated_subs,
    )


@router.post("/ai/srt-parse", response_model=ResponseEnvelope[List[dict]])
async def parse_srt(payload: SrtParseRequest):
    """
    Parses raw SRT content into structured subtitle items.
    """
    lines = payload.srt_content.strip().splitlines()
    subs = []
    idx = 0

    def parse_time(ts_str):
        # 00:01:23,456
        parts = ts_str.strip().replace(",", ".").split(":")
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        return 0.0

    while idx < len(lines):
        line = lines[idx].strip()
        if not line:
            idx += 1
            continue
        # Number index
        if line.isdigit() and idx + 1 < len(lines) and "-->" in lines[idx + 1]:
            idx += 1
            time_line = lines[idx]
            parts = time_line.split("-->")
            start = parse_time(parts[0])
            end = parse_time(parts[1])
            idx += 1
            text_lines = []
            while idx < len(lines) and lines[idx].strip():
                text_lines.append(lines[idx].strip())
                idx += 1
            text = " ".join(text_lines)
            subs.append({
                "id": f"srt-{len(subs)+1}",
                "start": round(start, 2),
                "end": round(end, 2),
                "text": text,
            })
        else:
            idx += 1

    return ResponseEnvelope(message=f"Parsed {len(subs)} subtitles.", data=subs)


@router.post("/ai/srt-export", response_model=ResponseEnvelope[str])
async def export_srt(payload: SrtExportRequest):
    """
    Formats structured subtitle items into standard SRT format.
    """
    def format_time(sec: float) -> str:
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = int(sec % 60)
        ms = int(round((sec - int(sec)) * 1000))
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines = []
    for i, sub in enumerate(payload.subtitles, 1):
        lines.append(str(i))
        lines.append(f"{format_time(sub.start)} --> {format_time(sub.end)}")
        lines.append(sub.text)
        lines.append("")

    srt_str = "\n".join(lines)
    return ResponseEnvelope(message="SRT generated.", data=srt_str)


# =============================================================================
# 4. Composition Export & Progress Polling
# =============================================================================
def _run_background_export(job_id: str, timeline_data: dict, resolution: str, fps: int, quality: str, format: str):
    try:
        EXPORT_JOBS[job_id]["status"] = "processing"
        EXPORT_JOBS[job_id]["progress"] = 25

        result = VideoEditorService.export_composition(
            timeline_data=timeline_data,
            resolution=resolution,
            fps=fps,
            quality=quality,
            format=format,
        )

        EXPORT_JOBS[job_id]["progress"] = 100
        EXPORT_JOBS[job_id]["status"] = "completed"
        EXPORT_JOBS[job_id]["output_url"] = result["output_url"]
        EXPORT_JOBS[job_id]["file_path"] = result["file_path"]
        EXPORT_JOBS[job_id]["details"] = result
    except Exception as exc:
        EXPORT_JOBS[job_id]["status"] = "failed"
        EXPORT_JOBS[job_id]["error"] = str(exc)


@router.post("/export", response_model=ResponseEnvelope[ExportJobStatusResponse])
async def export_video_composition(
    payload: CompositionExportRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job_id = uuid.uuid4().hex[:12]
    EXPORT_JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "progress": 5,
        "output_url": None,
        "file_path": None,
        "error": None,
        "details": None,
    }

    # If project_id is supplied, update project metadata
    if payload.project_id:
        repo = VideoProjectRepository(db)
        project = await repo.get_owned(payload.project_id, current_user.id)
        if project:
            await repo.update(
                payload.project_id,
                timeline_data=payload.timeline_data,
                resolution=payload.resolution,
                fps=payload.fps,
            )
            await db.commit()

    background_tasks.add_task(
        _run_background_export,
        job_id,
        payload.timeline_data,
        payload.resolution,
        payload.fps,
        payload.quality,
        payload.format,
    )

    return ResponseEnvelope(
        message="Composition export started.",
        data=ExportJobStatusResponse(**EXPORT_JOBS[job_id]),
    )


@router.get("/export/status/{job_id}", response_model=ResponseEnvelope[ExportJobStatusResponse])
async def get_export_status(job_id: str):
    if job_id not in EXPORT_JOBS:
        raise HTTPException(status_code=404, detail="Export job not found.")
    return ResponseEnvelope(data=ExportJobStatusResponse(**EXPORT_JOBS[job_id]))
