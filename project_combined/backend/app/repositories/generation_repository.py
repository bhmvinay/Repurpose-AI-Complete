import uuid
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import GenerationJob, GenerationStatus, GenerationType
from app.repositories.base_repository import BaseRepository


class GenerationRepository(BaseRepository[GenerationJob]):
    def __init__(self, db: AsyncSession):
        super().__init__(GenerationJob, db)

    async def list_for_owner(
        self,
        owner_id: uuid.UUID,
        *,
        job_type: Optional[GenerationType] = None,
        status: Optional[GenerationStatus] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[GenerationJob], int]:
        stmt = select(GenerationJob).where(GenerationJob.owner_id == owner_id)
        count_stmt = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id
        )
        if job_type:
            stmt = stmt.where(GenerationJob.job_type == job_type)
            count_stmt = count_stmt.where(GenerationJob.job_type == job_type)
        if status:
            stmt = stmt.where(GenerationJob.status == status)
            count_stmt = count_stmt.where(GenerationJob.status == status)

        stmt = stmt.order_by(GenerationJob.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        total = (await self.db.execute(count_stmt)).scalar_one()
        return result.scalars().all(), total

    async def list_for_content(self, content_item_id: uuid.UUID) -> Sequence[GenerationJob]:
        stmt = (
            select(GenerationJob)
            .where(GenerationJob.content_item_id == content_item_id)
            .order_by(GenerationJob.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def status_counts(self, owner_id: uuid.UUID) -> dict[str, int]:
        stmt = (
            select(GenerationJob.status, func.count())
            .where(GenerationJob.owner_id == owner_id)
            .group_by(GenerationJob.status)
        )
        result = await self.db.execute(stmt)
        return {status.value: count for status, count in result.all()}

    async def type_counts(self, owner_id: uuid.UUID) -> dict[str, int]:
        stmt = (
            select(GenerationJob.job_type, func.count())
            .where(GenerationJob.owner_id == owner_id)
            .group_by(GenerationJob.job_type)
        )
        result = await self.db.execute(stmt)
        return {job_type.value: count for job_type, count in result.all()}

    async def count_recent_by_type(
        self, owner_id: uuid.UUID, job_type: GenerationType, since_datetime
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(GenerationJob)
            .where(
                GenerationJob.owner_id == owner_id,
                GenerationJob.job_type == job_type,
                GenerationJob.created_at >= since_datetime,
            )
        )
        return (await self.db.execute(stmt)).scalar_one() or 0

    async def get_active_job_by_prompt(
        self, owner_id: uuid.UUID, job_type: GenerationType, prompt: str
    ) -> Optional[GenerationJob]:
        stmt = (
            select(GenerationJob)
            .where(
                GenerationJob.owner_id == owner_id,
                GenerationJob.job_type == job_type,
                GenerationJob.status.in_([GenerationStatus.QUEUED, GenerationStatus.PROCESSING]),
            )
            .order_by(GenerationJob.created_at.desc())
        )
        result = await self.db.execute(stmt)
        for job in result.scalars().all():
            job_prompt = (job.input_params or {}).get("prompt", "").strip()
            if job_prompt.lower() == prompt.strip().lower():
                return job
        return None
