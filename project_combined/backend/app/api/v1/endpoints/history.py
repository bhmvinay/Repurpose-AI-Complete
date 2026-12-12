from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.activity_log import ActivityLogResponse
from app.schemas.common import PaginatedResponse, ResponseEnvelope
from app.services.history_service import HistoryService

router = APIRouter(prefix="/history", tags=["History"])


@router.get("", response_model=ResponseEnvelope[PaginatedResponse[ActivityLogResponse]])
async def get_history(
    action: Optional[str] = Query(default=None, description="Filter by action, e.g. 'content.upload'"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await HistoryService(db).list_for_user(
        current_user.id, action=action, page=page, page_size=page_size
    )
    return ResponseEnvelope(data=result)
