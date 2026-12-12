"""
Celery tasks wrapping the async email service so callers (auth service,
generation tasks) never block the request/worker event loop on SMTP I/O.
"""
import asyncio

from app.services import email_service
from app.core.config import settings
from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.email_tasks.send_email_task", bind=True, max_retries=3)
def send_email_task(self, to: str, subject: str, html_body: str) -> None:
    if settings.APP_ENV == "local":
        return
    try:
        asyncio.run(email_service.send_email(to, subject, html_body))
    except Exception as exc:  # noqa: BLE001
        raise self.retry(exc=exc, countdown=15)
