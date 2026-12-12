import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user
from app.db.session import get_db
from app.models.content import ContentStatus, ContentType
from app.models.user import User
from app.schemas.common import PaginatedResponse, ResponseEnvelope
from app.schemas.content import (
    ContentItemResponse,
    ContentUploadResponse,
    ContentUpdateRequest,
)
from app.services.content_service import ContentService

router = APIRouter(prefix="/content", tags=["Upload & Content"])


@router.post("/upload", response_model=ResponseEnvelope[ContentUploadResponse])
async def upload_content(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    platforms: Optional[str] = Form(default=None, description="Comma-separated platform list"),
    current_user: User = Depends(get_current_user),
    ip: str = Depends(get_client_ip),
    db: AsyncSession = Depends(get_db),
):
    platform_list = [p.strip() for p in platforms.split(",")] if platforms else []
    content = await ContentService(db).upload(
        current_user.id, file, title=title, platforms=platform_list, ip=ip
    )
    return ResponseEnvelope(
        message="File uploaded successfully.",
        data=ContentUploadResponse(content=ContentItemResponse.model_validate(content)),
    )


@router.get("/history", response_model=ResponseEnvelope[PaginatedResponse[ContentItemResponse]])
async def content_history(
    content_type: Optional[ContentType] = None,
    status: Optional[ContentStatus] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await ContentService(db).list_for_owner(
        current_user.id, content_type=content_type, status=status, page=page, page_size=page_size
    )
    return ResponseEnvelope(data=result)


@router.get("/library", response_model=ResponseEnvelope[PaginatedResponse[ContentItemResponse]])
async def content_library(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Same underlying data as /history, filtered to completed items for the library view."""
    result = await ContentService(db).list_for_owner(
        current_user.id, content_type=None, status=ContentStatus.COMPLETED, page=page, page_size=page_size
    )
    return ResponseEnvelope(data=result)


@router.get("/{content_id}", response_model=ResponseEnvelope[ContentItemResponse])
async def get_content(
    content_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await ContentService(db).get_owned_or_404(content_id, current_user.id)
    return ResponseEnvelope(data=ContentItemResponse.model_validate(content))


@router.patch("/{content_id}", response_model=ResponseEnvelope[ContentItemResponse])
async def update_content(
    content_id: uuid.UUID,
    payload: ContentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await ContentService(db).update(content_id, current_user.id, payload)
    return ResponseEnvelope(message="Content updated.", data=ContentItemResponse.model_validate(content))


@router.delete("/{content_id}", response_model=ResponseEnvelope[None])
async def delete_content(
    content_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await ContentService(db).delete(content_id, current_user.id)
    return ResponseEnvelope(message="Content deleted.")
