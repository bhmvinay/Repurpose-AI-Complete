from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import Template
from app.repositories.base_repository import BaseRepository


class TemplateRepository(BaseRepository[Template]):
    def __init__(self, db: AsyncSession):
        super().__init__(Template, db)

    async def list_active(
        self, *, category: Optional[str] = None, offset: int = 0, limit: int = 50
    ) -> tuple[Sequence[Template], int]:
        stmt = select(Template).where(Template.is_active.is_(True))
        count_stmt = select(func.count()).select_from(Template).where(Template.is_active.is_(True))
        if category:
            stmt = stmt.where(Template.category == category)
            count_stmt = count_stmt.where(Template.category == category)
        stmt = stmt.order_by(Template.uses.desc()).offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        total = (await self.db.execute(count_stmt)).scalar_one()
        return result.scalars().all(), total
