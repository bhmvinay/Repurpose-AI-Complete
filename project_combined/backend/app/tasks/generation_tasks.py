"""
The single Celery task that executes every AI generation feature
(transcript, summary, caption, hashtags, translation, blog, social post,
text-to-video). Dispatching on `job.job_type` here -- rather than having a
separate task per feature -- keeps retry/backoff/logging/notification
behavior identical across all eight features and means adding a ninth
feature is a one-branch change, not a new task + new wiring.

Runs against the *sync* SQLAlchemy session because Celery workers execute
outside the asyncio event loop FastAPI uses.
"""
import os
import time
import uuid

from app.core.config import settings
from app.core.logging import get_logger
from app.models.content import ContentStatus, GenerationJob, GenerationStatus, GenerationType
from app.models.notification import NotificationType
from app.models.user import User
from app.services import email_service
from app.services.ai_provider import get_ai_provider
from app.tasks.celery_app import celery_app
from app.tasks.email_tasks import send_email_task

logger = get_logger(__name__)


@celery_app.task(
    name="app.tasks.generation_tasks.run_generation_job",
    bind=True,
    max_retries=3,
    default_retry_delay=20,
)
def run_generation_job(self, job_id: str) -> None:
    from app.db.session import get_sync_db  # local import: avoids loading asyncpg in worker import path

    db = get_sync_db()
    try:
        job: GenerationJob | None = db.get(GenerationJob, uuid.UUID(job_id))
        if job is None:
            logger.warning("generation_job_missing", job_id=job_id)
            return

        job.status = GenerationStatus.PROCESSING
        db.add(job)
        db.commit()

        content = job.content_item
        provider = get_ai_provider()
        started = time.monotonic()

        try:
            result = _dispatch(provider, job, content)
            job.status = GenerationStatus.COMPLETED
            job.result_text = result.get("text")
            job.result_json = result
            job.result_url = result.get("video_url") or result.get("image_url")
            job.tokens_used = result.get("tokens_used")
            job.processing_ms = int((time.monotonic() - started) * 1000)

            if content is not None:
                content.status = ContentStatus.COMPLETED
                content.file_url = job.result_url
                if result.get("thumbnail_url"):
                    content.thumbnail_url = result.get("thumbnail_url")
                elif result.get("image_url"):
                    content.thumbnail_url = result.get("image_url")
                db.add(content)

        except Exception as exc:  # noqa: BLE001
            job.status = GenerationStatus.FAILED
            job.error_message = str(exc)
            if content is not None:
                content.status = ContentStatus.FAILED
                db.add(content)
            logger.error("generation_job_failed", job_id=job_id, error=str(exc))

        db.add(job)
        db.commit()

        _notify_owner(db, job, content)

    finally:
        db.close()


def _dispatch(provider, job: GenerationJob, content) -> dict:
    params = job.input_params or {}
    job_type = job.job_type

    if job_type == GenerationType.TRANSCRIPT:
        return provider.transcribe(content.file_path if content else "", params.get("language"))

    source_text = (content.metadata_json or {}).get("transcript_text") if content else None
    source_text = source_text or (content.title if content else "") or params.get("prompt", "")

    if job_type == GenerationType.SUMMARY:
        return provider.summarize(source_text, params["max_length"], params["style"])
    if job_type == GenerationType.CAPTION:
        return provider.generate_caption(source_text, params["platform"], params["tone"])
    if job_type == GenerationType.HASHTAGS:
        return provider.generate_hashtags(source_text, params["platform"], params["count"])
    if job_type == GenerationType.TRANSLATION:
        return provider.translate(source_text, params["target_language"])
    if job_type == GenerationType.BLOG:
        return provider.generate_blog(
            source_text, params["tone"], params["word_count"], params.get("seo_keywords", [])
        )
    if job_type == GenerationType.SOCIAL_POST:
        return provider.generate_social_posts(source_text, params["platforms"], params["tone"])
    if job_type == GenerationType.VIDEO:
        keyframe_path = None
        keyframe_url = params.get("keyframe_url")
        if keyframe_url:
            fname = os.path.basename(keyframe_url)
            candidate = os.path.join(settings.UPLOAD_DIR, "generated", fname)
            if os.path.exists(candidate):
                keyframe_path = candidate
        return provider.generate_video(
            params["prompt"],
            params["duration_seconds"],
            params["aspect_ratio"],
            keyframe_file_path=keyframe_path,
            generation_mode=params.get("generation_mode", "text_to_video"),
        )
    if job_type == GenerationType.KEYWORDS:
        return provider.generate_keywords(source_text, params["count"])
    if job_type == GenerationType.SEO:
        return provider.generate_seo(source_text, params.get("target_keywords", []))
    if job_type == GenerationType.GRAMMAR:
        return provider.correct_grammar(source_text)
    if job_type == GenerationType.EMAIL:
        return provider.generate_email(source_text, params["purpose"], params["tone"])
    if job_type == GenerationType.LINKEDIN_POST:
        return provider.generate_linkedin_post(source_text, params["tone"])
    if job_type == GenerationType.INSTAGRAM_CAPTION:
        return provider.generate_instagram_caption(source_text, params["tone"])
    if job_type == GenerationType.TWITTER_THREAD:
        return provider.generate_twitter_thread(source_text, params["tone"], params["tweet_count"])
    if job_type == GenerationType.FACEBOOK_POST:
        return provider.generate_facebook_post(source_text, params["tone"])
    if job_type == GenerationType.YOUTUBE_DESCRIPTION:
        return provider.generate_youtube_description(source_text, params["video_title"])
    if job_type == GenerationType.VIDEO_SCRIPT:
        return provider.generate_video_script(source_text, params["duration_seconds"], params["style"])
    if job_type == GenerationType.IMAGE:
        return provider.generate_image(params["prompt"], params.get("negative_prompt", ""), params["aspect_ratio"])

    raise ValueError(f"Unsupported generation type: {job_type}")


def _notify_owner(db, job: GenerationJob, content) -> None:
    from app.models.notification import Notification

    user: User | None = db.get(User, job.owner_id)
    if not user:
        return

    notif_type = (
        NotificationType.JOB_COMPLETED if job.status == GenerationStatus.COMPLETED
        else NotificationType.JOB_FAILED
    )
    title = f"{job.job_type.value.replace('_', ' ').title()} " + (
        "completed" if job.status == GenerationStatus.COMPLETED else "failed"
    )
    message = (
        f"Your {job.job_type.value.replace('_', ' ')} for "
        f"'{content.title if content else 'your content'}' is ready."
        if job.status == GenerationStatus.COMPLETED
        else f"We couldn't finish your {job.job_type.value.replace('_', ' ')} request: {job.error_message}"
    )

    db.add(Notification(user_id=user.id, type=notif_type, title=title, message=message))
    db.commit()

    if job.status == GenerationStatus.COMPLETED:
        send_email_task.delay(
            user.email, title,
            email_service.render_job_completed_email(job.job_type.value, content.title if content else ""),
        )
