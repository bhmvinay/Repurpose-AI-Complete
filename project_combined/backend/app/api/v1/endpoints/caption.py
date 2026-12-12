import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import CaptionRequest, GenerationJobResponse
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/caption", tags=["Caption"])


@router.post("/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_caption(
    content_id: uuid.UUID,
    payload: CaptionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).caption(current_user.id, content_id, payload.platform, payload.tone)
    return ResponseEnvelope(message="Caption job queued.", data=GenerationJobResponse.model_validate(job))
