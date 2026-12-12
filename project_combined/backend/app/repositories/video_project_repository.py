import uuid
from typing import Optional, Sequence
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.video_project import VideoProject
from app.repositories.base_repository import BaseRepository


class VideoProjectRepository(BaseRepository[VideoProject]):
    def __init__(self, db: AsyncSession):
        super().__init__(VideoProject, db)

    async def list_for_owner(
        self,
        owner_id: uuid.UUID,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[VideoProject], int]:
        stmt = (
            select(VideoProject)
            .where(VideoProject.owner_id == owner_id)
            .order_by(VideoProject.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        count_stmt = (
            select(func.count())
            .select_from(VideoProject)
            .where(VideoProject.owner_id == owner_id)
        )
        result = await self.db.execute(stmt)
        total = (await self.db.execute(count_stmt)).scalar_one()
        return result.scalars().all(), total

    async def get_owned(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> Optional[VideoProject]:
        stmt = select(VideoProject).where(
            VideoProject.id == project_id, VideoProject.owner_id == owner_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
