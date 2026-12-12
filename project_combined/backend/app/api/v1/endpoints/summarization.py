import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, SummarizeRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/summarization", tags=["Summarization"])


@router.post("/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def summarize(
    content_id: uuid.UUID,
    payload: SummarizeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).summarize(current_user.id, content_id, payload.max_length, payload.style)
    return ResponseEnvelope(message="Summarization job queued.", data=GenerationJobResponse.model_validate(job))
