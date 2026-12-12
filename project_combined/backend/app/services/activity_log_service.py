"""
Activity/audit logging service. Every meaningful mutation in the system
calls `log_activity(...)` -- this powers both the user "History" feed and
the admin "Activity Logs" screen from a single source of truth.
"""
import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.activity_log_repository import ActivityLogRepository


async def log_activity(
    db: AsyncSession,
    *,
    user_id: Optional[uuid.UUID],
    action: str,
    description: str,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    meta: Optional[dict] = None,
) -> None:
    repo = ActivityLogRepository(db)
    await repo.create(
        user_id=user_id,
        action=action,
        description=description,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        meta=meta or {},
    )
    await db.commit()
