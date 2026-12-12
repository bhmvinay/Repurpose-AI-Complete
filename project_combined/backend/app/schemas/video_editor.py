import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class VideoProjectCreate(BaseModel):
    title: str = Field(default="Untitled Video Project", max_length=255)
    aspect_ratio: str = Field(default="9:16", pattern="^(16:9|9:16|1:1|4:5|21:9)$")
    resolution: str = Field(default="1080p", pattern="^(720p|1080p|4k)$")
    fps: int = Field(default=30, ge=24, le=60)
    timeline_data: Dict[str, Any] = Field(default_factory=dict)
    thumbnail_url: Optional[str] = None


class VideoProjectUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    duration_seconds: Optional[float] = None
    aspect_ratio: Optional[str] = Field(None, pattern="^(16:9|9:16|1:1|4:5|21:9)$")
    resolution: Optional[str] = Field(None, pattern="^(720p|1080p|4k)$")
    fps: Optional[int] = Field(None, ge=24, le=60)
    thumbnail_url: Optional[str] = None
    timeline_data: Optional[Dict[str, Any]] = None


class VideoProjectResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    duration_seconds: float
    aspect_ratio: str
    resolution: str
    fps: int
    thumbnail_url: Optional[str] = None
    timeline_data: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TrimRequest(BaseModel):
    video_url: str
    start_time: float = Field(ge=0.0)
    end_time: float = Field(gt=0.0)


class SplitRequest(BaseModel):
    video_url: str
    split_time: float = Field(gt=0.0)


class MergeRequest(BaseModel):
    video_urls: List[str]
    transition: Optional[str] = None  # fade, dissolve, wipe, slide, none


class CropRequest(BaseModel):
    video_url: str
    x: float = 0.0
    y: float = 0.0
    width: float = 1.0
    height: float = 1.0
    aspect_ratio: Optional[str] = None  # 16:9, 9:16, 1:1, etc.


class TransformRequest(BaseModel):
    video_url: str
    rotate_deg: int = 0  # 90, 180, 270
    flip_h: bool = False
    flip_v: bool = False


class SpeedRequest(BaseModel):
    video_url: str
    speed: float = Field(default=1.0, ge=0.25, le=4.0)


class ReverseRequest(BaseModel):
    video_url: str


class FreezeFrameRequest(BaseModel):
    video_url: str
    timestamp: float = Field(ge=0.0)
    duration: float = Field(default=2.0, ge=0.5, le=10.0)


class SilenceRemovalRequest(BaseModel):
    video_url: str
    threshold_db: float = Field(default=-30.0, ge=-60.0, le=-10.0)
    min_duration: float = Field(default=0.5, ge=0.2, le=5.0)


class SceneDetectionRequest(BaseModel):
    video_url: str
    threshold: float = Field(default=0.3, ge=0.1, le=0.9)


class AudioExtractRequest(BaseModel):
    video_url: str
    format: str = Field(default="mp3", pattern="^(mp3|wav|aac)$")


class VoiceoverRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    voice: str = Field(default="en-US-ChristopherNeural")
    rate: str = Field(default="+0%")


class SubtitleItem(BaseModel):
    id: str
    start: float
    end: float
    text: str
    words: Optional[List[Dict[str, Any]]] = None


class SubtitleGenerateRequest(BaseModel):
    video_url: str
    language: Optional[str] = "en"


class SubtitleTranslateRequest(BaseModel):
    subtitles: List[SubtitleItem]
    target_language: str


class SrtParseRequest(BaseModel):
    srt_content: str


class SrtExportRequest(BaseModel):
    subtitles: List[SubtitleItem]


class CompositionExportRequest(BaseModel):
    project_id: Optional[uuid.UUID] = None
    timeline_data: Dict[str, Any]
    resolution: str = Field(default="1080p", pattern="^(720p|1080p|4k)$")
    fps: int = Field(default=30, ge=24, le=60)
    quality: str = Field(default="high", pattern="^(draft|medium|high|ultra)$")
    format: str = Field(default="mp4", pattern="^(mp4|webm|mp3)$")


class ExportJobStatusResponse(BaseModel):
    job_id: str
    status: str  # queued, processing, completed, failed
    progress: int  # 0 to 100
    output_url: Optional[str] = None
    file_path: Optional[str] = None
    error: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
