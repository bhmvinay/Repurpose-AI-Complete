"""
User-facing view of their own activity log (distinct from /history, which
returns the same underlying rows -- kept as two routes since the frontend
may bind them to different screens: History = content timeline, Activity
Logs = security/audit style feed under Settings).
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.repositories.activity_log_repository import ActivityLogRepository
from app.schemas.activity_log import ActivityLogResponse
from app.schemas.common import PaginatedResponse, ResponseEnvelope

router = APIRouter(prefix="/activity-logs", tags=["Activity Logs"])


@router.get("", response_model=ResponseEnvelope[PaginatedResponse[ActivityLogResponse]])
async def my_activity_logs(
    action: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = ActivityLogRepository(db)
    items, total = await repo.list_filtered(
        user_id=current_user.id, action=action, offset=(page - 1) * page_size, limit=page_size
    )
    data = PaginatedResponse.build(
        [ActivityLogResponse.model_validate(i) for i in items], total, page, page_size
    )
    return ResponseEnvelope(data=data)
