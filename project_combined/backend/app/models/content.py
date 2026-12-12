import enum
import uuid

from sqlalchemy import JSON, BigInteger, Enum, Float, ForeignKey, String, Text
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base, TimestampMixin, UUIDPKMixin


class ContentType(str, enum.Enum):
    VIDEO = "video"
    AUDIO = "audio"
    TEXT = "text"
    IMAGE = "image"


class ContentStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DRAFT = "draft"


class GenerationType(str, enum.Enum):
    TRANSCRIPT = "transcript"
    SUMMARY = "summary"
    CAPTION = "caption"
    HASHTAGS = "hashtags"
    TRANSLATION = "translation"
    BLOG = "blog"
    SOCIAL_POST = "social_post"
    VIDEO = "video"
    KEYWORDS = "keywords"
    SEO = "seo"
    GRAMMAR = "grammar"
    EMAIL = "email"
    LINKEDIN_POST = "linkedin_post"
    INSTAGRAM_CAPTION = "instagram_caption"
    TWITTER_THREAD = "twitter_thread"
    FACEBOOK_POST = "facebook_post"
    YOUTUBE_DESCRIPTION = "youtube_description"
    VIDEO_SCRIPT = "video_script"
    IMAGE = "image"
    QUALITY_SCORE = "quality_score"
    SIMILARITY_SCORE = "similarity_score"
    SENTIMENT = "sentiment"


class GenerationStatus(str, enum.Enum):
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentItem(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "content_items"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[ContentType] = mapped_column(Enum(ContentType, name="content_type"), nullable=False)
    status: Mapped[ContentStatus] = mapped_column(
        Enum(ContentStatus, name="content_status"), default=ContentStatus.UPLOADED, nullable=False
    )
    platforms: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    thumbnail_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    owner: Mapped["User"] = relationship(back_populates="content_items")
    generation_jobs: Mapped[list["GenerationJob"]] = relationship(
        back_populates="content_item", cascade="all, delete-orphan"
    )
    exports: Mapped[list["ExportRecord"]] = relationship(
        back_populates="content_item", cascade="all, delete-orphan"
    )


class GenerationJob(UUIDPKMixin, TimestampMixin, Base):
    """
    One row per AI generation request (transcript, summary, caption,
    hashtags, translation, blog, social post, text-to-video). Celery
    workers update `status`/`result`/`error` as they progress, which lets
    the frontend poll a single history table for everything.
    """

    __tablename__ = "generation_jobs"

    content_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_type: Mapped[GenerationType] = mapped_column(Enum(GenerationType, name="generation_type"), nullable=False)
    status: Mapped[GenerationStatus] = mapped_column(
        Enum(GenerationStatus, name="generation_status"), default=GenerationStatus.PENDING, nullable=False
    )
    input_params: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    result_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    processing_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    content_item: Mapped["ContentItem"] = relationship(back_populates="generation_jobs")


class ExportRecord(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "export_records"

    content_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    export_format: Mapped[str] = mapped_column(String(20), nullable=False)  # pdf, docx, csv, json, zip
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    content_item: Mapped["ContentItem"] = relationship(back_populates="exports")


class Template(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "templates"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_template: Mapped[str] = mapped_column(Text, nullable=False)
    gradient: Mapped[str] = mapped_column(String(100), default="from-indigo-500 to-purple-500")
    uses: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
