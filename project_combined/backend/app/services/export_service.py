"""
Export service: bundles one or more completed generation results into a
downloadable file (pdf, docx, csv, json, zip). Kept synchronous/local for
small text exports; large/video exports should be routed through Celery
the same way generation jobs are (see tasks/export_tasks.py extension point).
"""
import csv
import io
import json
import uuid
import zipfile
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import NotFoundException, ValidationException
from app.repositories.export_repository import ExportRepository
from app.repositories.generation_repository import GenerationRepository
from app.services.activity_log_service import log_activity
from app.services.storage_service import get_storage_backend


class ExportService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ExportRepository(db)
        self.jobs = GenerationRepository(db)
        self.storage = get_storage_backend()

    async def export(
        self,
        owner_id: uuid.UUID,
        content_id: uuid.UUID,
        export_format: str,
        generation_job_ids: list[uuid.UUID],
    ):
        jobs = await self.jobs.list_for_content(content_id)
        jobs = [j for j in jobs if not generation_job_ids or j.id in generation_job_ids]
        if not jobs:
            raise NotFoundException("No matching generation results found to export.")

        export_dir = Path(settings.UPLOAD_DIR) / str(owner_id) / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{uuid.uuid4().hex}.{export_format}"
        file_path = export_dir / filename

        if export_format == "json":
            payload = [
                {
                    "job_type": j.job_type.value,
                    "status": j.status.value,
                    "result_text": j.result_text,
                    "result_json": j.result_json,
                }
                for j in jobs
            ]
            file_path.write_text(json.dumps(payload, indent=2, default=str))

        elif export_format == "csv":
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(["job_type", "status", "result_text"])
            for j in jobs:
                writer.writerow([j.job_type.value, j.status.value, (j.result_text or "").replace("\n", " ")])
            file_path.write_text(buffer.getvalue())

        elif export_format == "zip":
            with zipfile.ZipFile(file_path, "w") as zf:
                for j in jobs:
                    zf.writestr(f"{j.job_type.value}.txt", j.result_text or json.dumps(j.result_json or {}))

        elif export_format in ("pdf", "docx"):
            # Minimal text-based stand-in; swap in reportlab / python-docx
            # here for fully formatted output.
            combined = "\n\n".join(f"## {j.job_type.value}\n{j.result_text or ''}" for j in jobs)
            file_path.write_text(combined)

        else:
            raise ValidationException(f"Unsupported export format '{export_format}'.")

        record = await self.repo.create(
            content_item_id=content_id,
            owner_id=owner_id,
            export_format=export_format,
            file_path=str(file_path),
            file_url=self.storage.url_for(str(file_path.relative_to(settings.UPLOAD_DIR))),
        )
        await self.db.commit()

        await log_activity(
            self.db, user_id=owner_id, action="content.export",
            description=f"Exported {len(jobs)} result(s) as {export_format}.",
            resource_type="export_record", resource_id=str(record.id),
        )
        return record
