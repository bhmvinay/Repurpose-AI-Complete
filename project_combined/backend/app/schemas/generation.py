import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.content import GenerationStatus, GenerationType


class GenerationJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    content_item_id: uuid.UUID
    job_type: GenerationType
    status: GenerationStatus
    result_text: Optional[str] = None
    result_json: Optional[dict] = None
    result_url: Optional[str] = None
    error_message: Optional[str] = None
    tokens_used: Optional[int] = None
    processing_ms: Optional[int] = None
    created_at: datetime
    updated_at: datetime


# --- Request payloads per feature -----------------------------------------

class TranscribeRequest(BaseModel):
    language: Optional[str] = Field(default=None, description="ISO-639-1 hint, e.g. 'en'")


class SummarizeRequest(BaseModel):
    max_length: int = Field(default=150, ge=30, le=1000)
    style: str = Field(default="concise", pattern="^(concise|detailed|bullet_points|executive)$")


class CaptionRequest(BaseModel):
    platform: str = Field(default="instagram")
    tone: str = Field(default="engaging")


class HashtagRequest(BaseModel):
    platform: str = Field(default="instagram")
    count: int = Field(default=10, ge=1, le=30)


class TranslationRequest(BaseModel):
    target_language: str = Field(min_length=2, max_length=10, description="ISO-639-1 code, e.g. 'es'")


class BlogGenerationRequest(BaseModel):
    tone: str = Field(default="professional")
    word_count: int = Field(default=800, ge=200, le=3000)
    seo_keywords: list[str] = Field(default_factory=list)


class PostGenerationRequest(BaseModel):
    platforms: list[str] = Field(default_factory=lambda: ["twitter", "linkedin"])
    tone: str = Field(default="engaging")


class TextToVideoRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    duration_seconds: int = Field(default=6, ge=3, le=120)
    aspect_ratio: str = Field(default="16:9", pattern="^(16:9|9:16|1:1)$")
    voice: Optional[str] = None
    keyframe_url: Optional[str] = None
    generation_mode: Optional[str] = Field(
        default="text_to_video",
        description="'text_to_video' for genuine AI video or 'image_motion' for camera motion animation",
    )


class KeywordExtractionRequest(BaseModel):
    count: int = Field(default=10, ge=1, le=30)


class SEORequest(BaseModel):
    target_keywords: list[str] = Field(default_factory=list)


class GrammarCorrectionRequest(BaseModel):
    """No extra options -- grammar correction runs on the content's own text."""


class EmailGenerationRequest(BaseModel):
    purpose: str = Field(default="newsletter update")
    tone: str = Field(default="professional")


class LinkedInPostRequest(BaseModel):
    tone: str = Field(default="professional")


class InstagramCaptionRequest(BaseModel):
    tone: str = Field(default="engaging")


class TwitterThreadRequest(BaseModel):
    tone: str = Field(default="engaging")
    tweet_count: int = Field(default=5, ge=2, le=15)


class FacebookPostRequest(BaseModel):
    tone: str = Field(default="conversational")


class YouTubeDescriptionRequest(BaseModel):
    video_title: str = Field(min_length=1, max_length=200)


class VideoScriptRequest(BaseModel):
    duration_seconds: int = Field(default=60, ge=10, le=600)
    style: str = Field(default="energetic")


class TextToImageRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    negative_prompt: str = Field(default="")
    aspect_ratio: str = Field(default="1:1", pattern="^(16:9|9:16|1:1)$")


# --- Direct (non-job-queued) scoring requests: these run fast enough to
# return synchronously from the API rather than going through a Celery
# GenerationJob, so their responses are plain dicts, not GenerationJobResponse. ---

class QualityScoreRequest(BaseModel):
    text: str = Field(min_length=1)
    source_text: str = Field(default="")


class SimilarityScoreRequest(BaseModel):
    text_a: str = Field(min_length=1)
    text_b: str = Field(min_length=1)


class SentimentAnalysisRequest(BaseModel):
    text: str = Field(min_length=1)


class GenerateRequest(BaseModel):
    """Generic entry point matching the frontend's `contentApi.generate`."""

    type: str = Field(pattern="^(summary|caption|hashtags|social|translate|blog)$")
    options: dict[str, Any] = Field(default_factory=dict)


class IdeaSuiteRequest(BaseModel):
    idea: str = Field(min_length=3, max_length=500, description="The user's raw idea or topic")
    target_audience: Optional[str] = Field(default="Entrepreneurs & Creators")
    tone: str = Field(default="educational", pattern="^(educational|funny|motivational|storytelling|professional|viral-style)$")
    duration: int = Field(default=60, ge=15, le=300, description="Target duration in seconds")
    language: str = Field(default="en")
    platforms: list[str] = Field(
        default_factory=lambda: ["youtube", "instagram", "tiktok", "linkedin", "facebook", "x"]
    )
    video_style: str = Field(
        default="talking_head",
        pattern="^(talking_head|faceless|tutorial|storytelling|promotional)$"
    )

