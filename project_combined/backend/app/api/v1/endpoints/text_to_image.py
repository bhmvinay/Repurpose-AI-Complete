import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, TextToImageRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/text-to-image", tags=["Text-to-Image"])


@router.post("", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_image(
    payload: TextToImageRequest,
    content_id: Optional[uuid.UUID] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).text_to_image(
        current_user.id, payload.prompt, payload.negative_prompt, payload.aspect_ratio, content_id=content_id,
    )
    return ResponseEnvelope(message="Text-to-image job queued.", data=GenerationJobResponse.model_validate(job))
