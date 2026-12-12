import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import GenerationJobResponse, YouTubeDescriptionRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/youtube-description", tags=["YouTube Description"])


@router.post("/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_youtube_description(
    content_id: uuid.UUID,
    payload: YouTubeDescriptionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).youtube_description(current_user.id, content_id, payload.video_title)
    return ResponseEnvelope(
        message="YouTube description job queued.", data=GenerationJobResponse.model_validate(job)
    )
