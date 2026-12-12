import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ExportRequest(BaseModel):
    export_format: str = Field(pattern="^(pdf|docx|csv|json|zip)$")
    generation_job_ids: list[uuid.UUID] = Field(default_factory=list)


class ExportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    export_format: str
    file_url: str | None = None
    created_at: datetime
