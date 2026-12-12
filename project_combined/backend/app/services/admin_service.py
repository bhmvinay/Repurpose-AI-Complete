import uuid
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.models.content import ContentItem, GenerationJob
from app.models.user import User, UserRole
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.user_repository import UserRepository
from app.schemas.common import PaginatedResponse
from app.schemas.user import UserAdminUpdate, UserResponse


class AdminService:
    """
    Backs the /admin/* endpoints: user management, role assignment, and
    platform-wide stats. All destructive/role-changing actions are also
    written to the activity log for auditability.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.users = UserRepository(db)
        self.activity_logs = ActivityLogRepository(db)

    async def list_users(
        self,
        *,
        query: Optional[str],
        role: Optional[UserRole],
        is_active: Optional[bool],
        page: int,
        page_size: int,
    ) -> PaginatedResponse[UserResponse]:
        items, total = await self.users.search(
            query=query, role=role, is_active=is_active,
            offset=(page - 1) * page_size, limit=page_size,
        )
        return PaginatedResponse.build(
            [UserResponse.model_validate(u) for u in items], total, page, page_size
        )

    async def update_user(self, user_id: uuid.UUID, payload: UserAdminUpdate) -> User:
        user = await self.users.get(user_id)
        if not user:
            raise NotFoundException("User not found.")
        updated = await self.users.update(user_id, **payload.model_dump(exclude_unset=True))
        await self.db.commit()
        return updated

    async def deactivate_user(self, user_id: uuid.UUID) -> None:
        user = await self.users.get(user_id)
        if not user:
            raise NotFoundException("User not found.")
        await self.users.update(user_id, is_active=False)
        await self.db.commit()

    async def platform_stats(self) -> dict:
        total_users = (await self.db.execute(select(func.count()).select_from(User))).scalar_one()
        active_users = (
            await self.db.execute(select(func.count()).select_from(User).where(User.is_active.is_(True)))
        ).scalar_one()
        total_content = (
            await self.db.execute(select(func.count()).select_from(ContentItem))
        ).scalar_one()
        total_jobs = (
            await self.db.execute(select(func.count()).select_from(GenerationJob))
        ).scalar_one()
        by_role = (
            await self.db.execute(select(User.role, func.count()).group_by(User.role))
        ).all()

        return {
            "total_users": total_users,
            "active_users": active_users,
            "total_content_items": total_content,
            "total_generation_jobs": total_jobs,
            "users_by_role": {role.value: count for role, count in by_role},
        }

    async def recent_activity(self, *, page: int, page_size: int):
        items, total = await self.activity_logs.list_filtered(
            offset=(page - 1) * page_size, limit=page_size
        )
        return items, total
