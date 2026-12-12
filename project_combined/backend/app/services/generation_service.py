"""
Generation service: the single fan-in point for every AI feature
(transcription, summarization, caption, hashtags, translation, blog,
social post, text-to-video). It creates a `GenerationJob` row synchronously
(so the API can return a job id immediately) and hands the actual AI work
off to a Celery task, keeping request/response latency low regardless of
how slow the underlying model call is.
"""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BadRequestException, NotFoundException
from app.models.content import GenerationJob, GenerationStatus, GenerationType
from app.repositories.content_repository import ContentRepository
from app.repositories.generation_repository import GenerationRepository
from app.schemas.common import PaginatedResponse
from app.schemas.generation import GenerationJobResponse
from app.services.activity_log_service import log_activity
from app.tasks.generation_tasks import run_generation_job


class GenerationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.jobs = GenerationRepository(db)
        self.content = ContentRepository(db)

    async def _create_and_dispatch(
        self,
        owner_id: uuid.UUID,
        content_id: uuid.UUID,
        job_type: GenerationType,
        input_params: dict[str, Any],
    ) -> GenerationJob:
        content = await self.content.get_owned(content_id, owner_id)
        if not content:
            raise NotFoundException("Content item not found.")

        job = await self.jobs.create(
            content_item_id=content_id,
            owner_id=owner_id,
            job_type=job_type,
            status=GenerationStatus.QUEUED,
            input_params=input_params,
        )
        await self.db.commit()

        if settings.APP_ENV == "local":
            import threading
            threading.Thread(
                target=lambda jid: run_generation_job.apply(args=[jid]),
                args=(str(job.id),),
                daemon=True,
            ).start()
        else:
            async_result = run_generation_job.delay(str(job.id))
            await self.jobs.update(job.id, celery_task_id=async_result.id)
            await self.db.commit()

        await log_activity(
            self.db, user_id=owner_id, action=f"generation.{job_type.value}.queued",
            description=f"Queued {job_type.value} job for '{content.title}'.",
            resource_type="generation_job", resource_id=str(job.id),
        )
        return await self.jobs.get(job.id)

    # --- Public per-feature entry points ---------------------------------

    async def transcribe(self, owner_id, content_id, language: str | None) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.TRANSCRIPT, {"language": language}
        )

    async def summarize(self, owner_id, content_id, max_length: int, style: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.SUMMARY,
            {"max_length": max_length, "style": style},
        )

    async def caption(self, owner_id, content_id, platform: str, tone: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.CAPTION, {"platform": platform, "tone": tone}
        )

    async def hashtags(self, owner_id, content_id, platform: str, count: int) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.HASHTAGS, {"platform": platform, "count": count}
        )

    async def translate(self, owner_id, content_id, target_language: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.TRANSLATION, {"target_language": target_language}
        )

    async def blog(self, owner_id, content_id, tone: str, word_count: int, keywords: list[str]) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.BLOG,
            {"tone": tone, "word_count": word_count, "seo_keywords": keywords},
        )

    async def social_post(self, owner_id, content_id, platforms: list[str], tone: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.SOCIAL_POST,
            {"platforms": platforms, "tone": tone},
        )

    async def text_to_video(
        self,
        owner_id,
        prompt: str,
        duration_seconds: int,
        aspect_ratio: str,
        content_id: uuid.UUID | None = None,
        keyframe_url: str | None = None,
        generation_mode: str = "text_to_video",
    ) -> GenerationJob:
        """
        Text-to-video is generative rather than derived from an upload, so
        when the caller doesn't reference an existing asset (matching the
        frontend's standalone `/video/generate` call) we auto-create a
        placeholder ContentItem to hold the eventual video output.
        """
        from app.models.content import ContentStatus, ContentType

        since = datetime.now(timezone.utc) - timedelta(hours=24)
        used_count = await self.jobs.count_recent_by_type(owner_id, GenerationType.VIDEO, since)
        if used_count >= settings.FREE_DAILY_VIDEO_LIMIT:
            raise BadRequestException(
                f"Free daily video generation limit reached ({used_count}/{settings.FREE_DAILY_VIDEO_LIMIT}). "
                "Please wait until your free quota resets tomorrow."
            )

        if content_id is None:
            placeholder = await self.content.create(
                owner_id=owner_id,
                title=prompt[:120],
                content_type=ContentType.VIDEO,
                status=ContentStatus.PROCESSING,
                platforms=[],
                file_path="",
            )
            await self.db.commit()
            content_id = placeholder.id

        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.VIDEO,
            {
                "prompt": prompt,
                "duration_seconds": duration_seconds,
                "aspect_ratio": aspect_ratio,
                "keyframe_url": keyframe_url,
                "generation_mode": generation_mode,
            },
        )

    async def keywords(self, owner_id, content_id, count: int) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.KEYWORDS, {"count": count}
        )

    async def seo(self, owner_id, content_id, target_keywords: list[str]) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.SEO, {"target_keywords": target_keywords}
        )

    async def grammar(self, owner_id, content_id) -> GenerationJob:
        return await self._create_and_dispatch(owner_id, content_id, GenerationType.GRAMMAR, {})

    async def email(self, owner_id, content_id, purpose: str, tone: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.EMAIL, {"purpose": purpose, "tone": tone}
        )

    async def linkedin_post(self, owner_id, content_id, tone: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.LINKEDIN_POST, {"tone": tone}
        )

    async def instagram_caption(self, owner_id, content_id, tone: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.INSTAGRAM_CAPTION, {"tone": tone}
        )

    async def twitter_thread(self, owner_id, content_id, tone: str, tweet_count: int) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.TWITTER_THREAD, {"tone": tone, "tweet_count": tweet_count}
        )

    async def facebook_post(self, owner_id, content_id, tone: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.FACEBOOK_POST, {"tone": tone}
        )

    async def youtube_description(self, owner_id, content_id, video_title: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.YOUTUBE_DESCRIPTION, {"video_title": video_title}
        )

    async def video_script(self, owner_id, content_id, duration_seconds: int, style: str) -> GenerationJob:
        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.VIDEO_SCRIPT,
            {"duration_seconds": duration_seconds, "style": style},
        )

    async def text_to_image(
        self, owner_id, prompt: str, negative_prompt: str, aspect_ratio: str, content_id: uuid.UUID | None = None,
    ) -> GenerationJob:
        """Generative rather than derived from an upload -- same placeholder pattern as `text_to_video`."""
        from app.models.content import ContentStatus, ContentType

        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise BadRequestException("Image prompt cannot be empty.")

        # 1. Prevent accidental duplicate in-flight requests
        active_job = await self.jobs.get_active_job_by_prompt(owner_id, GenerationType.IMAGE, clean_prompt)
        if active_job:
            raise BadRequestException(
                "An image generation request with this exact prompt is already in progress. "
                "Please wait for it to finish to prevent duplicate charges."
            )

        # 2. Configurable maximum daily limit to control API costs
        since = datetime.now(timezone.utc) - timedelta(hours=24)
        used_count = await self.jobs.count_recent_by_type(owner_id, GenerationType.IMAGE, since)
        limit = getattr(settings, "MAX_IMAGE_GENERATION_LIMIT", settings.FREE_DAILY_IMAGE_LIMIT)
        if used_count >= limit:
            raise BadRequestException(
                f"Image generation limit reached ({used_count}/{limit} images today). "
                "This limit prevents unexpected API costs. You can adjust MAX_IMAGE_GENERATION_LIMIT in backend/.env."
            )

        if content_id is None:
            placeholder = await self.content.create(
                owner_id=owner_id, title=clean_prompt[:120], content_type=ContentType.IMAGE,
                status=ContentStatus.PROCESSING, platforms=[], file_path="",
            )
            await self.db.commit()
            content_id = placeholder.id

        return await self._create_and_dispatch(
            owner_id, content_id, GenerationType.IMAGE,
            {"prompt": clean_prompt, "negative_prompt": negative_prompt, "aspect_ratio": aspect_ratio},
        )

    # --- Read paths -------------------------------------------------------

    async def get_owned_job(self, job_id: uuid.UUID, owner_id: uuid.UUID) -> GenerationJob:
        job = await self.jobs.get(job_id)
        if not job or job.owner_id != owner_id:
            raise NotFoundException("Generation job not found.")
        return job

    async def list_for_content(self, content_id: uuid.UUID, owner_id: uuid.UUID):
        content = await self.content.get_owned(content_id, owner_id)
        if not content:
            raise NotFoundException("Content item not found.")
        return await self.jobs.list_for_content(content_id)

    async def list_for_owner(
        self, owner_id: uuid.UUID, *, job_type, status, page: int, page_size: int
    ) -> PaginatedResponse[GenerationJobResponse]:
        items, total = await self.jobs.list_for_owner(
            owner_id, job_type=job_type, status=status,
            offset=(page - 1) * page_size, limit=page_size,
        )
        return PaginatedResponse.build(
            [GenerationJobResponse.model_validate(i) for i in items], total, page, page_size
        )

    async def get_user_quota(self, owner_id: uuid.UUID) -> dict[str, Any]:
        since = datetime.now(timezone.utc) - timedelta(hours=24)
        images_used = await self.jobs.count_recent_by_type(owner_id, GenerationType.IMAGE, since)
        videos_used = await self.jobs.count_recent_by_type(owner_id, GenerationType.VIDEO, since)
        img_limit = getattr(settings, "MAX_IMAGE_GENERATION_LIMIT", settings.FREE_DAILY_IMAGE_LIMIT)

        active_img = "FLUX.1 Diffusion (Black Forest Labs)"
        if settings.IMAGE_PROVIDER == "bytez":
            active_img = f"Bytez ({settings.BYTEZ_IMAGE_MODEL})"
        elif settings.IMAGE_PROVIDER == "openai":
            active_img = f"OpenAI ({settings.OPENAI_IMAGE_MODEL})"
        elif settings.IMAGE_PROVIDER == "huggingface" or (settings.IMAGE_PROVIDER == "auto" and settings.HF_TOKEN):
            active_img = "Hugging Face (FLUX.1-schnell)"
        elif settings.IMAGE_PROVIDER in ("flux", "auto"):
            active_img = "FLUX.1 Diffusion (Black Forest Labs)"

        from app.services.media_generator import _get_replicate_token
        replicate_tok = _get_replicate_token()

        active_vid = "Replicate (REPLICATE_API_TOKEN required)"
        if bool(replicate_tok):
            active_vid = "Replicate (minimax/video-01)"
        elif settings.VIDEO_PROVIDER == "bytez" and bool((settings.BYTEZ_API_KEY or "").strip()):
            active_vid = f"Bytez ({settings.BYTEZ_VIDEO_MODEL})"
        elif settings.VIDEO_PROVIDER == "ffmpeg_motion":
            active_vid = "Image Motion Video (FFmpeg Pan/Zoom)"

        return {
            "images_used": images_used,
            "images_limit": img_limit,
            "images_remaining": max(0, img_limit - images_used),
            "videos_used": videos_used,
            "videos_limit": settings.FREE_DAILY_VIDEO_LIMIT,
            "videos_remaining": max(0, settings.FREE_DAILY_VIDEO_LIMIT - videos_used),
            "hf_token_configured": bool(settings.HF_TOKEN),
            "openai_configured": bool((settings.OPENAI_API_KEY or "").strip()),
            "bytez_configured": bool((settings.BYTEZ_API_KEY or "").strip()),
            "replicate_configured": bool(replicate_tok),
            "active_image_provider": active_img,
            "active_video_mode": active_vid,
            "is_paid_provider": settings.IMAGE_PROVIDER in ("openai", "replicate"),
        }
