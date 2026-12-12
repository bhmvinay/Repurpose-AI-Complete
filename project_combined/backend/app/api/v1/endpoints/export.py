import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.export import ExportRequest, ExportResponse
from app.services.export_service import ExportService

router = APIRouter(prefix="/export", tags=["Export"])


@router.post("/{content_id}", response_model=ResponseEnvelope[ExportResponse])
async def export_content(
    content_id: uuid.UUID,
    payload: ExportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    record = await ExportService(db).export(
        current_user.id, content_id, payload.export_format, payload.generation_job_ids
    )
    return ResponseEnvelope(message="Export generated.", data=ExportResponse.model_validate(record))
