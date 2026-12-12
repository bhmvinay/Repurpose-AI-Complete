"""
Application configuration.

Centralized, typed settings loaded from environment variables / .env file.
Uses pydantic-settings so every value is validated at process start-up
rather than failing deep inside a request handler.
"""
from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic import AnyUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_backend_dir = Path(__file__).resolve().parent.parent.parent
_root_dir = _backend_dir.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(
            str(_backend_dir / ".env"),
            str(_root_dir / ".env"),
            ".env",
        ),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Application ---
    APP_NAME: str = "Repurpose AI Backend"
    APP_ENV: Literal["development", "staging", "production", "test", "local"] = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "local-dev-secret-change-me"
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        return v

    # --- JWT ---
    JWT_SECRET_KEY: str = "local-jwt-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- OAuth ---
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = ""

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./repurpose_ai.db"
    ASYNC_DATABASE_URL: str = "sqlite+aiosqlite:///./repurpose_ai.db"
    POSTGRES_USER: str = "repurpose"
    POSTGRES_PASSWORD: str = "repurpose"
    POSTGRES_DB: str = "repurpose_ai"

    # --- Redis / Celery ---
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    RATE_LIMIT_REDIS_URL: str = "redis://localhost:6379/3"

    # --- AI Providers ---
    OPENAI_API_KEY: str = ""
    OPENAI_WHISPER_MODEL: str = "whisper-1"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_IMAGE_MODEL: str = "gpt-image-2.5-flare"
    HF_TOKEN: str = ""
    BYTEZ_API_KEY: str = ""
    BYTEZ_IMAGE_MODEL: str = "black-forest-labs/FLUX.1-schnell"
    BYTEZ_VIDEO_MODEL: str = "ali-vilab/text-to-video-ms-1.7b"
    IMAGE_PROVIDER: str = "auto"  # "auto" | "bytez" | "openai" | "huggingface" | "pollinations"
    VIDEO_PROVIDER: str = "auto"  # "auto" | "bytez" | "replicate" | "ffmpeg_motion"
    REPLICATE_API_TOKEN: str = ""
    MAX_IMAGE_GENERATION_LIMIT: int = 20
    FREE_DAILY_IMAGE_LIMIT: int = 20
    FREE_DAILY_VIDEO_LIMIT: int = 10
    # "mock" lets the whole API run & be graded/tested with zero external
    # credentials; "live" calls the real OpenAI endpoints; "local" runs the
    # self-hosted model suite in app.ai_engine (Whisper/Llama3/BERT/T5/
    # Sentence-Transformers/SDXL/SVD) -- see app/ai_engine/config.py for its
    # model-selection env vars (WHISPER_MODEL_ID, LLAMA_MODEL_ID, AI_DEVICE, etc).
    AI_PROVIDER_MODE: Literal["mock", "live", "local"] = "mock"

    # --- Storage ---
    UPLOAD_DIR: str = str(_backend_dir / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 500
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    S3_BUCKET_NAME: str = ""

    @field_validator("UPLOAD_DIR", mode="after")
    @classmethod
    def resolve_upload_dir(cls, v: str) -> str:
        import os
        if not os.path.isabs(v):
            return str(_backend_dir / v.lstrip("./"))
        return v
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_REGION: str = "us-east-1"

    # --- Email ---
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = "notifications@repurpose.ai"
    MAIL_FROM_NAME: str = "Repurpose AI"
    MAIL_SERVER: str = "smtp.mailtrap.io"
    MAIL_PORT: int = 587
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False

    # --- Rate limiting ---
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_AUTH_PER_MINUTE: int = 10

    # --- Logging ---
    LOG_LEVEL: str = "INFO"
    LOG_JSON: bool = True

    @property
    def ALLOWED_EXTENSIONS(self) -> set:
        return {
            ".mp4", ".mov", ".avi", ".mkv", ".webm",
            ".mp3", ".wav", ".m4a", ".aac",
            ".txt", ".pdf", ".docx",
            ".jpg", ".jpeg", ".png", ".webp",
        }


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton -- avoids re-parsing env on every import."""
    return Settings()


settings = get_settings()
