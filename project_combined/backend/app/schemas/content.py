import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.content import ContentStatus, ContentType


class ContentItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    content_type: ContentType
    status: ContentStatus
    platforms: list[str]
    file_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    mime_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    duration_seconds: Optional[float] = None
    language: str
    created_at: datetime
    updated_at: datetime


class ContentUploadResponse(BaseModel):
    content: ContentItemResponse
    message: str = "File uploaded successfully and queued for processing."


class ContentUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=500)
    platforms: Optional[list[str]] = None
    status: Optional[ContentStatus] = None


class TemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    category: str
    description: str
    gradient: str
    uses: int
