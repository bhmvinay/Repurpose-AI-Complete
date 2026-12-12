"""
In-app notification service (bell icon feed) -- separate from transactional
email, though the two are usually triggered together from Celery tasks.
"""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import NotificationType
from app.repositories.notification_repository import NotificationRepository
from app.schemas.common import PaginatedResponse
from app.schemas.notification import NotificationResponse


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = NotificationRepository(db)

    async def create(
        self,
        user_id: uuid.UUID,
        *,
        type: NotificationType,
        title: str,
        message: str,
        link: str | None = None,
    ):
        notif = await self.repo.create(
            user_id=user_id, type=type, title=title, message=message, link=link
        )
        await self.db.commit()
        return notif

    async def list_for_user(
        self, user_id: uuid.UUID, *, unread_only: bool, page: int, page_size: int
    ) -> PaginatedResponse[NotificationResponse]:
        items, total = await self.repo.list_for_user(
            user_id, unread_only=unread_only, offset=(page - 1) * page_size, limit=page_size
        )
        return PaginatedResponse.build(
            [NotificationResponse.model_validate(i) for i in items], total, page, page_size
        )

    async def unread_count(self, user_id: uuid.UUID) -> int:
        return await self.repo.unread_count(user_id)

    async def mark_read(self, user_id: uuid.UUID, notification_ids: list[uuid.UUID]) -> None:
        await self.repo.mark_read(user_id, notification_ids)
        await self.db.commit()

    async def mark_all_read(self, user_id: uuid.UUID) -> None:
        await self.repo.mark_all_read(user_id)
        await self.db.commit()
