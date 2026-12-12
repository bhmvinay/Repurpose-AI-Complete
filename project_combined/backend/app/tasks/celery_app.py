"""
Celery application factory. Started as its own process (see
docker/docker-compose.yml `worker` and `beat` services) -- never imported
into the request/response path directly, only via `.delay()`/`.apply_async()`.
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "repurpose_ai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.generation_tasks",
        "app.tasks.email_tasks",
        "app.tasks.maintenance_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=60 * 15,  # hard kill after 15 minutes
    task_soft_time_limit=60 * 10,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=200,
    task_acks_late=True,
    task_default_retry_delay=10,
    result_expires=60 * 60 * 24,
    task_always_eager=settings.APP_ENV == "local",
    task_store_eager_result=True,
)

# Periodic housekeeping (celery beat).
celery_app.conf.beat_schedule = {
    "cleanup-stale-jobs-every-hour": {
        "task": "app.tasks.maintenance_tasks.cleanup_stale_jobs",
        "schedule": crontab(minute=0),
    },
    "purge-expired-refresh-tokens-daily": {
        "task": "app.tasks.maintenance_tasks.purge_expired_refresh_tokens",
        "schedule": crontab(hour=3, minute=0),
    },
}
