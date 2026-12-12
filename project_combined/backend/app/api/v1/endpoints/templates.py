from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.common import PaginatedResponse, ResponseEnvelope
from app.schemas.content import TemplateResponse
from app.repositories.template_repository import TemplateRepository

router = APIRouter(prefix="/templates", tags=["Templates"])


@router.get("", response_model=ResponseEnvelope[PaginatedResponse[TemplateResponse]])
async def list_templates(
    category: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    repo = TemplateRepository(db)
    items, total = await repo.list_active(category=category, offset=(page - 1) * page_size, limit=page_size)
    data = PaginatedResponse.build(
        [TemplateResponse.model_validate(i) for i in items], total, page, page_size
    )
    return ResponseEnvelope(data=data)
