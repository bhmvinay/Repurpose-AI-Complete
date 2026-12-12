import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, TextToVideoRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/text-to-video", tags=["Text-to-Video"])


@router.post("", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_video(
    payload: TextToVideoRequest,
    content_id: Optional[uuid.UUID] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).text_to_video(
        current_user.id,
        payload.prompt,
        payload.duration_seconds,
        payload.aspect_ratio,
        content_id=content_id,
        keyframe_url=payload.keyframe_url,
        generation_mode=payload.generation_mode or "text_to_video",
    )
    return ResponseEnvelope(message="Text-to-video job queued.", data=GenerationJobResponse.model_validate(job))

