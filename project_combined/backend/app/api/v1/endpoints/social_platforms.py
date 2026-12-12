"""
Platform-specific social post endpoints: LinkedIn, Instagram, Twitter/X
thread, and Facebook. `post.py` already covers the generic multi-platform
`generate_social_posts` fan-out; these give each platform its own tuned
endpoint/request shape (e.g. Twitter's `tweet_count`) for callers that want
a single-platform result rather than a multi-platform bundle.
"""
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import (
    FacebookPostRequest,
    GenerationJobResponse,
    InstagramCaptionRequest,
    LinkedInPostRequest,
    TwitterThreadRequest,
)
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/social", tags=["Platform Social Posts"])


@router.post("/linkedin/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_linkedin_post(
    content_id: uuid.UUID,
    payload: LinkedInPostRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).linkedin_post(current_user.id, content_id, payload.tone)
    return ResponseEnvelope(message="LinkedIn post job queued.", data=GenerationJobResponse.model_validate(job))


@router.post("/instagram/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_instagram_caption(
    content_id: uuid.UUID,
    payload: InstagramCaptionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).instagram_caption(current_user.id, content_id, payload.tone)
    return ResponseEnvelope(message="Instagram caption job queued.", data=GenerationJobResponse.model_validate(job))


@router.post("/twitter/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_twitter_thread(
    content_id: uuid.UUID,
    payload: TwitterThreadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).twitter_thread(current_user.id, content_id, payload.tone, payload.tweet_count)
    return ResponseEnvelope(message="Twitter thread job queued.", data=GenerationJobResponse.model_validate(job))


@router.post("/facebook/{content_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_facebook_post(
    content_id: uuid.UUID,
    payload: FacebookPostRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).facebook_post(current_user.id, content_id, payload.tone)
    return ResponseEnvelope(message="Facebook post job queued.", data=GenerationJobResponse.model_validate(job))
