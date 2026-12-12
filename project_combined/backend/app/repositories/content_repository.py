import uuid
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import ContentItem, ContentStatus, ContentType
from app.repositories.base_repository import BaseRepository


class ContentRepository(BaseRepository[ContentItem]):
    def __init__(self, db: AsyncSession):
        super().__init__(ContentItem, db)

    async def list_for_owner(
        self,
        owner_id: uuid.UUID,
        *,
        content_type: Optional[ContentType] = None,
        status: Optional[ContentStatus] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[ContentItem], int]:
        stmt = select(ContentItem).where(ContentItem.owner_id == owner_id)
        count_stmt = select(func.count()).select_from(ContentItem).where(ContentItem.owner_id == owner_id)

        if content_type:
            stmt = stmt.where(ContentItem.content_type == content_type)
            count_stmt = count_stmt.where(ContentItem.content_type == content_type)
        if status:
            stmt = stmt.where(ContentItem.status == status)
            count_stmt = count_stmt.where(ContentItem.status == status)

        stmt = stmt.order_by(ContentItem.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        total = (await self.db.execute(count_stmt)).scalar_one()
        return result.scalars().all(), total

    async def get_owned(self, content_id: uuid.UUID, owner_id: uuid.UUID) -> Optional[ContentItem]:
        stmt = select(ContentItem).where(
            ContentItem.id == content_id, ContentItem.owner_id == owner_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def total_storage_bytes(self, owner_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.sum(ContentItem.file_size_bytes), 0)).where(
            ContentItem.owner_id == owner_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def platform_breakdown(self, owner_id: uuid.UUID) -> dict[str, int]:
        stmt = select(ContentItem.platforms).where(ContentItem.owner_id == owner_id)
        result = await self.db.execute(stmt)
        counts: dict[str, int] = {}
        for (platforms,) in result.all():
            for p in platforms or []:
                counts[p] = counts.get(p, 0) + 1
        return counts
