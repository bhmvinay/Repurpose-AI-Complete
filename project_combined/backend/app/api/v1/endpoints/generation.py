import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.exceptions import BadRequestException
from app.db.session import get_db
from app.models.content import ContentItem, ContentStatus, ContentType, GenerationJob, GenerationStatus, GenerationType
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import (
    GenerateRequest,
    GenerationJobResponse,
    IdeaSuiteRequest,
    TextToImageRequest,
    TextToVideoRequest,
)
from app.services.generation_service import GenerationService
from app.services.idea_suite_generator import generate_full_content_suite

router = APIRouter(tags=["Generation (Frontend-compatible)"])


@router.post("/generation/idea-suite", response_model=ResponseEnvelope[dict])
async def generate_idea_suite_endpoint(
    payload: IdeaSuiteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Generates a complete, structured content package from a raw idea for multiple platforms.
    Stores the result in the database as a ContentItem for the user.
    """
    import time
    from app.services.activity_log_service import log_activity

    try:
        t_start = time.time()
        data = generate_full_content_suite(
            idea=payload.idea,
            target_audience=payload.target_audience or "Entrepreneurs & Creators",
            tone=payload.tone,
            duration=payload.duration,
            language=payload.language,
            platforms=payload.platforms,
            video_style=payload.video_style,
        )
        elapsed_ms = int((time.time() - t_start) * 1000)

        # Store in SQLite database as ContentItem
        try:
            content = ContentItem(
                owner_id=current_user.id,
                title=f"Suite: {payload.idea[:80]}",
                content_type=ContentType.TEXT,
                status=ContentStatus.COMPLETED,
                platforms=payload.platforms,
                file_path="idea_incubator_suite",
                metadata_json={
                    "idea": payload.idea,
                    "target_audience": payload.target_audience,
                    "tone": payload.tone,
                    "duration": payload.duration,
                    "video_style": payload.video_style,
                    "suite": data,
                },
            )
            db.add(content)
            await db.flush()

            # Record generation job
            job = GenerationJob(
                content_item_id=content.id,
                owner_id=current_user.id,
                job_type=GenerationType.VIDEO_SCRIPT,
                status=GenerationStatus.COMPLETED,
                result_text=data["script"]["fullSpokenScript"],
                result_json=data,
                processing_ms=elapsed_ms or 500,
            )
            db.add(job)
            await db.flush()

            await log_activity(
                db=db,
                user_id=current_user.id,
                action="content.generate_suite",
                description=f"Generated full content suite for '{payload.idea[:50]}'",
                meta={"platform": "Idea Incubator", "content_id": str(content.id)},
            )
            await db.commit()
            data["content_item_id"] = str(content.id)
            data["job_id"] = str(job.id)
        except Exception:
            await db.rollback()

        return ResponseEnvelope(message="Full Content Suite generated successfully.", data=data)

    except Exception as exc:
        raise BadRequestException(f"Content suite generation failed: {str(exc)}") from exc



@router.post("/content/{content_id}/transcribe", response_model=ResponseEnvelope[GenerationJobResponse])
async def transcribe_content(
    content_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).transcribe(current_user.id, content_id, language=None)
    return ResponseEnvelope(message="Transcription job queued.", data=GenerationJobResponse.model_validate(job))


@router.post("/content/{content_id}/generate", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_content(
    content_id: uuid.UUID,
    payload: GenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Generic dispatcher matching the frontend's `contentApi.generate(id, type)`
    call. Maps the short `type` value onto the appropriately-typed
    generation job, using sensible defaults for any options not supplied.
    """
    service = GenerationService(db)
    opts = payload.options

    if payload.type == "summary":
        job = await service.summarize(
            current_user.id, content_id, opts.get("max_length", 150), opts.get("style", "concise")
        )
    elif payload.type == "caption":
        job = await service.caption(
            current_user.id, content_id, opts.get("platform", "instagram"), opts.get("tone", "engaging")
        )
    elif payload.type == "hashtags":
        job = await service.hashtags(
            current_user.id, content_id, opts.get("platform", "instagram"), opts.get("count", 10)
        )
    elif payload.type == "social":
        job = await service.social_post(
            current_user.id, content_id, opts.get("platforms", ["twitter", "linkedin"]),
            opts.get("tone", "engaging"),
        )
    elif payload.type == "translate":
        target = opts.get("target_language")
        if not target:
            raise BadRequestException("`options.target_language` is required for translation.")
        job = await service.translate(current_user.id, content_id, target)
    elif payload.type == "blog":
        job = await service.blog(
            current_user.id, content_id, opts.get("tone", "professional"),
            opts.get("word_count", 800), opts.get("seo_keywords", []),
        )
    else:
        raise BadRequestException(f"Unsupported generation type '{payload.type}'.")

    return ResponseEnvelope(message=f"{payload.type} job queued.", data=GenerationJobResponse.model_validate(job))


@router.post("/video/generate", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_video_standalone(
    payload: TextToVideoRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).text_to_video(
        current_user.id,
        payload.prompt,
        payload.duration_seconds,
        payload.aspect_ratio,
        keyframe_url=payload.keyframe_url,
        generation_mode=payload.generation_mode or "text_to_video",
    )
    return ResponseEnvelope(message="Video generation job queued.", data=GenerationJobResponse.model_validate(job))



@router.post("/image/generate", response_model=ResponseEnvelope[GenerationJobResponse])
async def generate_image_standalone(
    payload: TextToImageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await GenerationService(db).text_to_image(
        current_user.id, payload.prompt, payload.negative_prompt, payload.aspect_ratio
    )
    return ResponseEnvelope(message="Image generation job queued.", data=GenerationJobResponse.model_validate(job))


@router.get("/generation/quota", response_model=ResponseEnvelope[dict])
async def get_generation_quota(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    quota = await GenerationService(db).get_user_quota(current_user.id)
    return ResponseEnvelope(data=quota)


@router.get("/generation/history", response_model=ResponseEnvelope[list[GenerationJobResponse]])
async def get_generation_history(
    job_type: str | None = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.content import GenerationType
    filter_type = None
    if job_type == "image":
        filter_type = GenerationType.IMAGE
    elif job_type == "video":
        filter_type = GenerationType.VIDEO

    paginated = await GenerationService(db).list_for_owner(
        current_user.id, job_type=filter_type, status=None, page=1, page_size=limit
    )
    return ResponseEnvelope(data=paginated.items)


@router.get("/jobs/{job_id}", response_model=ResponseEnvelope[GenerationJobResponse])
async def get_generation_job(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Poll a single generation job's status/result -- used by the frontend after queuing any job."""
    job = await GenerationService(db).get_owned_job(job_id, current_user.id)
    return ResponseEnvelope(data=GenerationJobResponse.model_validate(job))


@router.get(
    "/content/{content_id}/jobs", response_model=ResponseEnvelope[list[GenerationJobResponse]]
)
async def list_jobs_for_content(
    content_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    jobs = await GenerationService(db).list_for_content(content_id, current_user.id)
    return ResponseEnvelope(data=[GenerationJobResponse.model_validate(j) for j in jobs])
