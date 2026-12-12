import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, VideoScriptRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/video-script", tags=["Video Script"])


@router.post("/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_video_script(
    content_id: uuid.UUID,
    payload: VideoScriptRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).video_script(
        current_user.id, content_id, payload.duration_seconds, payload.style
    )
    return ResponseEnvelope(message="Video script job queued.", data=GenerationJobResponse.model_validate(job))
