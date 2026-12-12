import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.activity_log import ActivityLogResponse
from app.schemas.common import PaginatedResponse, ResponseEnvelope
from app.schemas.user import UserAdminUpdate, UserResponse
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


@router.get("/users", response_model=ResponseEnvelope[PaginatedResponse[UserResponse]])
async def list_users(
    q: Optional[str] = Query(default=None, description="Search by name or email"),
    role: Optional[UserRole] = None,
    is_active: Optional[bool] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    result = await AdminService(db).list_users(
        query=q, role=role, is_active=is_active, page=page, page_size=page_size
    )
    return ResponseEnvelope(data=result)


@router.patch("/users/{user_id}", response_model=ResponseEnvelope[UserResponse])
async def update_user(user_id: uuid.UUID, payload: UserAdminUpdate, db: AsyncSession = Depends(get_db)):
    user = await AdminService(db).update_user(user_id, payload)
    return ResponseEnvelope(message="User updated.", data=UserResponse.model_validate(user))


@router.delete("/users/{user_id}", response_model=ResponseEnvelope[None])
async def deactivate_user(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await AdminService(db).deactivate_user(user_id)
    return ResponseEnvelope(message="User deactivated.")


@router.get("/stats", response_model=ResponseEnvelope[dict])
async def platform_stats(db: AsyncSession = Depends(get_db)):
    stats = await AdminService(db).platform_stats()
    return ResponseEnvelope(data=stats)


@router.get("/activity-logs", response_model=ResponseEnvelope[PaginatedResponse[ActivityLogResponse]])
async def admin_activity_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    items, total = await AdminService(db).recent_activity(page=page, page_size=page_size)
    data = PaginatedResponse.build(
        [ActivityLogResponse.model_validate(i) for i in items], total, page, page_size
    )
    return ResponseEnvelope(data=data)
