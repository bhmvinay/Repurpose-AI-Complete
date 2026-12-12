"""
History service: unified, filterable feed across uploads, generations and
exports for the frontend's /history screen. Built on top of the activity
log rather than re-querying every domain table separately.
"""
import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.activity_log_repository import ActivityLogRepository
from app.schemas.activity_log import ActivityLogResponse
from app.schemas.common import PaginatedResponse


class HistoryService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ActivityLogRepository(db)

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        action: Optional[str],
        page: int,
        page_size: int,
    ) -> PaginatedResponse[ActivityLogResponse]:
        items, total = await self.repo.list_filtered(
            user_id=user_id, action=action, offset=(page - 1) * page_size, limit=page_size
        )
        return PaginatedResponse.build(
            [ActivityLogResponse.model_validate(i) for i in items], total, page, page_size
        )
