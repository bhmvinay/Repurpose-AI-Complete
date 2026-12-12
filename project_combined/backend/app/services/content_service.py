import mimetypes
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.content import ContentItem, ContentStatus, ContentType
from app.repositories.content_repository import ContentRepository
from app.schemas.common import PaginatedResponse
from app.schemas.content import ContentItemResponse, ContentUpdateRequest
from app.services.activity_log_service import log_activity
from app.services.storage_service import get_storage_backend

_VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
_AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac"}
_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def _infer_content_type(filename: str) -> ContentType:
    ext = Path(filename).suffix.lower()
    if ext in _VIDEO_EXT:
        return ContentType.VIDEO
    if ext in _AUDIO_EXT:
        return ContentType.AUDIO
    if ext in _IMAGE_EXT:
        return ContentType.IMAGE
    return ContentType.TEXT


class ContentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ContentRepository(db)
        self.storage = get_storage_backend()

    async def upload(
        self,
        owner_id: uuid.UUID,
        file: UploadFile,
        *,
        title: str | None = None,
        platforms: list[str] | None = None,
        ip: str | None = None,
    ) -> ContentItem:
        file_path, file_url, size_bytes = await self.storage.save(file, subdir=str(owner_id))
        mime_type = file.content_type or mimetypes.guess_type(file.filename or "")[0]

        content = await self.repo.create(
            owner_id=owner_id,
            title=title or (file.filename or "Untitled upload"),
            content_type=_infer_content_type(file.filename or ""),
            status=ContentStatus.UPLOADED,
            platforms=platforms or [],
            file_path=file_path,
            file_url=file_url,
            mime_type=mime_type,
            file_size_bytes=size_bytes,
        )
        await self.db.commit()

        await log_activity(
            self.db, user_id=owner_id, action="content.upload",
            description=f"Uploaded '{content.title}'.",
            resource_type="content_item", resource_id=str(content.id), ip_address=ip,
        )
        return content

    async def get_owned_or_404(self, content_id: uuid.UUID, owner_id: uuid.UUID) -> ContentItem:
        content = await self.repo.get_owned(content_id, owner_id)
        if not content:
            raise NotFoundException("Content item not found.")
        return content

    async def list_for_owner(
        self,
        owner_id: uuid.UUID,
        *,
        content_type: ContentType | None,
        status: ContentStatus | None,
        page: int,
        page_size: int,
    ) -> PaginatedResponse[ContentItemResponse]:
        items, total = await self.repo.list_for_owner(
            owner_id, content_type=content_type, status=status,
            offset=(page - 1) * page_size, limit=page_size,
        )
        return PaginatedResponse.build(
            [ContentItemResponse.model_validate(i) for i in items], total, page, page_size
        )

    async def update(
        self, content_id: uuid.UUID, owner_id: uuid.UUID, payload: ContentUpdateRequest
    ) -> ContentItem:
        await self.get_owned_or_404(content_id, owner_id)
        updated = await self.repo.update(content_id, **payload.model_dump(exclude_unset=True))
        await self.db.commit()
        return updated

    async def delete(self, content_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        content = await self.get_owned_or_404(content_id, owner_id)
        self.storage.delete(content.file_path)
        await self.repo.delete(content_id)
        await self.db.commit()
        await log_activity(
            self.db, user_id=owner_id, action="content.delete",
            description=f"Deleted '{content.title}'.",
            resource_type="content_item", resource_id=str(content_id),
        )
