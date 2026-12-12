from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse, ResponseEnvelope
from app.schemas.notification import NotificationMarkReadRequest, NotificationResponse
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=ResponseEnvelope[PaginatedResponse[NotificationResponse]])
async def list_notifications(
    unread_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await NotificationService(db).list_for_user(
        current_user.id, unread_only=unread_only, page=page, page_size=page_size
    )
    return ResponseEnvelope(data=result)


@router.get("/unread-count", response_model=ResponseEnvelope[dict])
async def unread_count(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    count = await NotificationService(db).unread_count(current_user.id)
    return ResponseEnvelope(data={"unread_count": count})


@router.post("/mark-read", response_model=ResponseEnvelope[None])
async def mark_read(
    payload: NotificationMarkReadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await NotificationService(db).mark_read(current_user.id, payload.notification_ids)
    return ResponseEnvelope(message="Notifications marked as read.")


@router.post("/mark-all-read", response_model=ResponseEnvelope[None])
async def mark_all_read(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await NotificationService(db).mark_all_read(current_user.id)
    return ResponseEnvelope(message="All notifications marked as read.")
