import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity_log import ActivityLog
from app.models.content import ContentItem, ContentStatus, ContentType, GenerationJob, GenerationStatus, GenerationType
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.content_repository import ContentRepository
from app.repositories.generation_repository import GenerationRepository
from app.schemas.analytics import DashboardStatsResponse


class DashboardService:
    """
    Backs the single `/dashboard` widget-aggregation endpoint.
    All metrics are calculated directly from verified database records
    belonging to the authenticated user.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.content = ContentRepository(db)
        self.generations = GenerationRepository(db)
        self.activity_logs = ActivityLogRepository(db)

    async def get_stats(self, owner_id: uuid.UUID) -> DashboardStatsResponse:
        now = datetime.now(timezone.utc)

        # 1. Real Content Generated: count actual successfully completed content records
        content_stmt = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.status == ContentStatus.COMPLETED,
        )
        content_generated = (await self.db.execute(content_stmt)).scalar_one() or 0

        # Total content records (including uploaded and drafts)
        total_content = await self.content.count(owner_id=owner_id)

        # 2. Videos Generated: count actual completed video-generation records
        video_job_stmt = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type == GenerationType.VIDEO,
            GenerationJob.status == GenerationStatus.COMPLETED,
        )
        video_jobs_count = (await self.db.execute(video_job_stmt)).scalar_one() or 0

        video_item_stmt = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.content_type == ContentType.VIDEO,
            ContentItem.status == ContentStatus.COMPLETED,
        )
        video_items_count = (await self.db.execute(video_item_stmt)).scalar_one() or 0
        videos_generated = max(video_jobs_count, video_items_count)

        # 3. Images Generated: count actual completed image-generation records
        image_job_stmt = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type == GenerationType.IMAGE,
            GenerationJob.status == GenerationStatus.COMPLETED,
        )
        image_jobs_count = (await self.db.execute(image_job_stmt)).scalar_one() or 0

        image_item_stmt = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.content_type == ContentType.IMAGE,
            ContentItem.status == ContentStatus.COMPLETED,
        )
        image_items_count = (await self.db.execute(image_item_stmt)).scalar_one() or 0
        images_generated = max(image_jobs_count, image_items_count)

        # 4. Storage Used: calculate actual stored file sizes
        storage_bytes = await self.content.total_storage_bytes(owner_id)
        if storage_bytes >= 1024 * 1024 * 1024:
            storage_used_formatted = f"{storage_bytes / (1024 * 1024 * 1024):.1f} GB"
        elif storage_bytes >= 1024 * 1024:
            storage_used_formatted = f"{storage_bytes / (1024 * 1024):.1f} MB"
        elif storage_bytes > 0:
            storage_used_formatted = f"{storage_bytes / 1024:.1f} KB"
        else:
            storage_used_formatted = "0 MB"

        # 5. Credits Remaining: real billing credit balance if implemented; otherwise None
        credits_remaining = None

        # 6. Average Processing Time: calculate from actual completed job timings
        avg_stmt = select(func.avg(GenerationJob.processing_ms)).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.status == GenerationStatus.COMPLETED,
            GenerationJob.processing_ms > 0,
        )
        avg_ms = (await self.db.execute(avg_stmt)).scalar_one_or_none()
        avg_processing_time_seconds = round(float(avg_ms) / 1000.0, 1) if avg_ms else None

        # 7. Content Quality Score: real scoring method if exists, otherwise None ("Not measured")
        content_quality_score = None

        # Status counts & active jobs
        status_counts = await self.generations.status_counts(owner_id)
        active_jobs = status_counts.get(GenerationStatus.PROCESSING.value, 0) + status_counts.get(
            GenerationStatus.QUEUED.value, 0
        )

        # Real weekly data (last 7 days by day name)
        days_map: dict[str, int] = {}
        for i in range(6, -1, -1):
            d = (now - timedelta(days=i)).date()
            days_map[d.strftime("%Y-%m-%d")] = 0

        since_7d = now - timedelta(days=7)
        daily_stmt = (
            select(func.date(ContentItem.created_at), func.count())
            .where(ContentItem.owner_id == owner_id, ContentItem.created_at >= since_7d)
            .group_by(func.date(ContentItem.created_at))
        )
        daily_rows = (await self.db.execute(daily_stmt)).all()
        for date_val, count in daily_rows:
            d_key = str(date_val)
            if d_key in days_map:
                days_map[d_key] += count

        weekly_data = []
        for d_key, count in days_map.items():
            dt = datetime.strptime(d_key, "%Y-%m-%d")
            weekly_data.append({"name": dt.strftime("%a"), "value": count})

        # Real platform split
        platform_counts = await self.content.platform_breakdown(owner_id)
        platform_split = [
            {"name": p.capitalize(), "value": count}
            for p, count in sorted(platform_counts.items(), key=lambda kv: -kv[1])
        ]

        # Recent content items
        recent_content_items, _ = await self.content.list_for_owner(owner_id, offset=0, limit=6)
        recent_content = [
            {
                "id": str(c.id),
                "title": c.title,
                "type": c.content_type.value,
                "status": c.status.value,
                "platforms": c.platforms,
                "createdAt": c.created_at.isoformat() if c.created_at else "",
            }
            for c in recent_content_items
        ]

        # Recent activity: query user activity logs first
        recent_logs, _ = await self.activity_logs.list_filtered(user_id=owner_id, offset=0, limit=8)
        recent_activity: list[dict] = []
        for a in recent_logs:
            act_lower = (a.action or "").lower()
            if "video" in act_lower:
                act_type = "video"
            elif "image" in act_lower:
                act_type = "image"
            elif "upload" in act_lower:
                act_type = "upload"
            else:
                act_type = "generate"

            time_str = "Recently"
            if a.created_at:
                diff = now - (a.created_at.replace(tzinfo=timezone.utc) if a.created_at.tzinfo is None else a.created_at)
                sec = diff.total_seconds()
                if sec < 60:
                    time_str = "Just now"
                elif sec < 3600:
                    time_str = f"{int(sec // 60)} min ago"
                elif sec < 86400:
                    time_str = f"{int(sec // 3600)} hr ago"
                else:
                    time_str = a.created_at.strftime("%b %d")

            recent_activity.append({
                "id": str(a.id),
                "type": act_type,
                "title": a.description or a.action,
                "time": time_str,
                "platform": (a.meta or {}).get("platform") or "AI Pipeline",
            })

        # If no audit logs yet, feed directly from completed content items
        if not recent_activity and recent_content_items:
            for item in recent_content_items[:6]:
                act_type = "generate"
                if item.content_type == ContentType.VIDEO:
                    act_type = "video"
                elif item.content_type == ContentType.IMAGE:
                    act_type = "image"
                elif item.status == ContentStatus.UPLOADED:
                    act_type = "upload"

                recent_activity.append({
                    "id": f"item-{item.id}",
                    "type": act_type,
                    "title": item.title,
                    "time": "Recently",
                    "platform": item.platforms[0].capitalize() if item.platforms else "Pipeline",
                })

        today_count = sum(
            1
            for c in recent_content_items
            if c.created_at and c.created_at.date() == now.date()
        )

        return DashboardStatsResponse(
            content_generated=content_generated,
            videos_generated=videos_generated,
            images_generated=images_generated,
            storage_used_bytes=storage_bytes,
            storage_used_formatted=storage_used_formatted,
            credits_remaining=credits_remaining,
            avg_processing_time_seconds=avg_processing_time_seconds,
            content_quality_score=content_quality_score,
            total_content=total_content,
            active_jobs=active_jobs,
            completed_today=today_count,
            total_exports=0,
            weekly_data=weekly_data,
            platform_split=platform_split,
            recent_content=recent_content,
            recent_activity=recent_activity,
            quick_stats={
                "completed": status_counts.get(GenerationStatus.COMPLETED.value, 0),
                "failed": status_counts.get(GenerationStatus.FAILED.value, 0),
            },
        )
