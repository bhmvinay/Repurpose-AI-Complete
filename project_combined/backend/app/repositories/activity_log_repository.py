import uuid
from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.activity_log import ActivityLog
from app.repositories.base_repository import BaseRepository


class ActivityLogRepository(BaseRepository[ActivityLog]):
    def __init__(self, db: AsyncSession):
        super().__init__(ActivityLog, db)

    async def list_filtered(
        self,
        *,
        user_id: Optional[uuid.UUID] = None,
        action: Optional[str] = None,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[ActivityLog], int]:
        stmt = select(ActivityLog).options(selectinload(ActivityLog.user))
        count_stmt = select(func.count()).select_from(ActivityLog)

        if user_id:
            stmt = stmt.where(ActivityLog.user_id == user_id)
            count_stmt = count_stmt.where(ActivityLog.user_id == user_id)
        if action:
            stmt = stmt.where(ActivityLog.action == action)
            count_stmt = count_stmt.where(ActivityLog.action == action)
        if start:
            stmt = stmt.where(ActivityLog.created_at >= start)
            count_stmt = count_stmt.where(ActivityLog.created_at >= start)
        if end:
            stmt = stmt.where(ActivityLog.created_at <= end)
            count_stmt = count_stmt.where(ActivityLog.created_at <= end)

        stmt = stmt.order_by(ActivityLog.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        total = (await self.db.execute(count_stmt)).scalar_one()
        return result.scalars().all(), total
