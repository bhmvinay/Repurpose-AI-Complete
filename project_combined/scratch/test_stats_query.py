import asyncio
import os
import sys
import uuid
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from sqlalchemy import select, func
from app.db.session import AsyncSessionLocal
from app.models.content import ContentItem, ContentStatus, ContentType, GenerationJob, GenerationStatus, GenerationType, ExportRecord
from app.models.user import User

async def run_check():
    async with AsyncSessionLocal() as session:
        # Get admin user
        user = (await session.execute(select(User).where(User.email == "admin@repurpose.ai"))).scalar_one_or_none()
        if not user:
            print("User not found")
            return
        owner_id = user.id
        print(f"Checking metrics for user: {user.email} ({owner_id})")

        # 1. Content generated:
        # Successfully generated content records
        stmt_content = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.status == ContentStatus.COMPLETED
        )
        content_count = (await session.execute(stmt_content)).scalar_one()
        print("Completed Content Items:", content_count)

        # Successfully completed generation jobs
        stmt_gen_jobs = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.status == GenerationStatus.COMPLETED
        )
        gen_jobs_count = (await session.execute(stmt_gen_jobs)).scalar_one()
        print("Completed Generation Jobs:", gen_jobs_count)

        # 2. Videos generated:
        stmt_videos = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type == GenerationType.VIDEO,
            GenerationJob.status == GenerationStatus.COMPLETED
        )
        videos_gen_count = (await session.execute(stmt_videos)).scalar_one()

        stmt_content_videos = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.content_type == ContentType.VIDEO,
            ContentItem.status == ContentStatus.COMPLETED
        )
        content_videos_count = (await session.execute(stmt_content_videos)).scalar_one()
        print(f"Videos: {videos_gen_count} gen jobs, {content_videos_count} content items")

        # 3. Images generated:
        stmt_images = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type == GenerationType.IMAGE,
            GenerationJob.status == GenerationStatus.COMPLETED
        )
        images_gen_count = (await session.execute(stmt_images)).scalar_one()

        stmt_content_images = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.content_type == ContentType.IMAGE,
            ContentItem.status == ContentStatus.COMPLETED
        )
        content_images_count = (await session.execute(stmt_content_images)).scalar_one()
        print(f"Images: {images_gen_count} gen jobs, {content_images_count} content items")

        # 4. Storage used:
        stmt_storage = select(func.coalesce(func.sum(ContentItem.file_size_bytes), 0)).where(
            ContentItem.owner_id == owner_id
        )
        total_storage_bytes = (await session.execute(stmt_storage)).scalar_one()
        print("Total storage bytes:", total_storage_bytes, f"({round(total_storage_bytes / (1024*1024), 2)} MB)")

        # 5. Average processing time:
        stmt_proc_ms = select(func.avg(GenerationJob.processing_ms)).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.status == GenerationStatus.COMPLETED,
            GenerationJob.processing_ms.isnot(None),
            GenerationJob.processing_ms > 0
        )
        avg_ms = (await session.execute(stmt_proc_ms)).scalar_one()
        print("Average processing ms:", avg_ms, f"({round(avg_ms / 1000.0, 1) if avg_ms else 'None'}s)")

        # 6. Quality score:
        # Check if quality score exists
        stmt_quality = select(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type == GenerationType.QUALITY_SCORE,
            GenerationJob.status == GenerationStatus.COMPLETED
        )
        quality_jobs = (await session.execute(stmt_quality)).scalars().all()
        print("Quality score jobs count:", len(quality_jobs))

if __name__ == "__main__":
    asyncio.run(run_check())
