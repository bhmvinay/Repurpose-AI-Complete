import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, KeywordExtractionRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/keywords", tags=["Keyword Extraction"])


@router.post("/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def extract_keywords(
    content_id: uuid.UUID,
    payload: KeywordExtractionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).keywords(current_user.id, content_id, payload.count)
    return ResponseEnvelope(message="Keyword extraction job queued.", data=GenerationJobResponse.model_validate(job))
