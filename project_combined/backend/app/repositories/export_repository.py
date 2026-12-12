from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import ExportRecord
from app.repositories.base_repository import BaseRepository


class ExportRepository(BaseRepository[ExportRecord]):
    def __init__(self, db: AsyncSession):
        super().__init__(ExportRecord, db)
