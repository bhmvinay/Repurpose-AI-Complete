import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, TranscribeRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/speech-to-text", tags=["Speech-to-Text"])


@router.post("/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def speech_to_text(
    content_id: uuid.UUID,
    payload: TranscribeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).transcribe(current_user.id, content_id, payload.language)
    return ResponseEnvelope(message="Speech-to-text job queued.", data=GenerationJobResponse.model_validate(job))
