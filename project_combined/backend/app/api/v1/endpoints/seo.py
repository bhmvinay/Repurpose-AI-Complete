import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, SEORequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/seo", tags=["SEO"])


@router.post("/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_seo(
    content_id: uuid.UUID,
    payload: SEORequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).seo(current_user.id, content_id, payload.target_keywords)
    return ResponseEnvelope(message="SEO generation job queued.", data=GenerationJobResponse.model_validate(job))
