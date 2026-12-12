"""
Periodic housekeeping tasks scheduled via Celery beat (see celery_app.py).
"""
from datetime import datetime, timedelta, timezone

from app.core.logging import get_logger
from app.models.content import GenerationJob, GenerationStatus
from app.models.user import RefreshToken
from app.tasks.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(name="app.tasks.maintenance_tasks.cleanup_stale_jobs")
def cleanup_stale_jobs() -> int:
    """Fail any job stuck in PROCESSING/QUEUED for over an hour (worker crash, etc.)."""
    from app.db.session import get_sync_db

    db = get_sync_db()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
        stale = (
            db.query(GenerationJob)
            .filter(
                GenerationJob.status.in_([GenerationStatus.PROCESSING, GenerationStatus.QUEUED]),
                GenerationJob.updated_at < cutoff,
            )
            .all()
        )
        for job in stale:
            job.status = GenerationStatus.FAILED
            job.error_message = "Job timed out and was automatically marked as failed."
        db.commit()
        logger.info("cleanup_stale_jobs_done", count=len(stale))
        return len(stale)
    finally:
        db.close()


@celery_app.task(name="app.tasks.maintenance_tasks.purge_expired_refresh_tokens")
def purge_expired_refresh_tokens() -> int:
    from app.db.session import get_sync_db

    db = get_sync_db()
    try:
        now = datetime.now(timezone.utc)
        deleted = (
            db.query(RefreshToken)
            .filter((RefreshToken.expires_at < now) | (RefreshToken.revoked.is_(True)))
            .delete(synchronize_session=False)
        )
        db.commit()
        logger.info("purge_expired_refresh_tokens_done", count=deleted)
        return deleted
    finally:
        db.close()
