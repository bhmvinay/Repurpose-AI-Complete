import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import ContentItem, ContentStatus, ContentType, ExportRecord, GenerationJob, GenerationStatus, GenerationType
from app.repositories.content_repository import ContentRepository
from app.repositories.generation_repository import GenerationRepository
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    AnalyticsUsageResponse,
    PlatformBreakdown,
    UsageDataPoint,
)

_RANGE_DAYS = {"7d": 7, "30d": 30, "90d": 90}


class AnalyticsService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.content = ContentRepository(db)
        self.generations = GenerationRepository(db)

    async def overview(self, owner_id: uuid.UUID, range_key: str = "30d") -> AnalyticsOverviewResponse:
        days = _RANGE_DAYS.get(range_key, 30)
        now = datetime.now(timezone.utc)
        start_date = now - timedelta(days=days)

        # 1. Total content in period
        stmt_period = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.created_at >= start_date,
        )
        total_content_period = (await self.db.execute(stmt_period)).scalar_one() or 0

        # Video count in period
        v_item_stmt = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.content_type == ContentType.VIDEO,
            ContentItem.created_at >= start_date,
        )
        v_item_count = (await self.db.execute(v_item_stmt)).scalar_one() or 0
        v_job_stmt = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type == GenerationType.VIDEO,
            GenerationJob.status == GenerationStatus.COMPLETED,
            GenerationJob.created_at >= start_date,
        )
        v_job_count = (await self.db.execute(v_job_stmt)).scalar_one() or 0
        videos_count_period = max(v_item_count, v_job_count)

        # Image count in period
        i_item_stmt = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.content_type == ContentType.IMAGE,
            ContentItem.created_at >= start_date,
        )
        i_item_count = (await self.db.execute(i_item_stmt)).scalar_one() or 0
        i_job_stmt = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type == GenerationType.IMAGE,
            GenerationJob.status == GenerationStatus.COMPLETED,
            GenerationJob.created_at >= start_date,
        )
        i_job_count = (await self.db.execute(i_job_stmt)).scalar_one() or 0
        images_count_period = max(i_item_count, i_job_count)

        # Text count in period
        t_item_stmt = select(func.count()).select_from(ContentItem).where(
            ContentItem.owner_id == owner_id,
            ContentItem.content_type == ContentType.TEXT,
            ContentItem.created_at >= start_date,
        )
        t_item_count = (await self.db.execute(t_item_stmt)).scalar_one() or 0
        t_job_stmt = select(func.count()).select_from(GenerationJob).where(
            GenerationJob.owner_id == owner_id,
            GenerationJob.job_type.in_([
                GenerationType.BLOG,
                GenerationType.SOCIAL_POST,
                GenerationType.CAPTION,
                GenerationType.SUMMARY,
                GenerationType.TRANSCRIPT,
                GenerationType.HASHTAGS,
                GenerationType.TRANSLATION,
                GenerationType.VIDEO_SCRIPT,
            ]),
            GenerationJob.status == GenerationStatus.COMPLETED,
            GenerationJob.created_at >= start_date,
        )
        t_job_count = (await self.db.execute(t_job_stmt)).scalar_one() or 0
        text_count_period = max(t_item_count, t_job_count)

        # Content volume over the period
        daily_vol_stmt = (
            select(func.date(ContentItem.created_at), func.count())
            .where(ContentItem.owner_id == owner_id, ContentItem.created_at >= start_date)
            .group_by(func.date(ContentItem.created_at))
        )
        daily_vol_rows = dict((await self.db.execute(daily_vol_stmt)).all())

        content_volume = []
        if days <= 7:
            for i in range(days - 1, -1, -1):
                d = (now - timedelta(days=i)).date()
                d_str = d.strftime("%Y-%m-%d")
                content_volume.append({
                    "name": d.strftime("%a %d"),
                    "value": daily_vol_rows.get(d_str, daily_vol_rows.get(d, 0)),
                })
        elif days <= 30:
            # Group into 5-day intervals or weekly buckets
            interval = 5
            for i in range(0, days, interval):
                bucket_start = (start_date + timedelta(days=i)).date()
                bucket_end = (start_date + timedelta(days=min(i + interval - 1, days - 1))).date()
                count = sum(
                    cnt for d_key, cnt in daily_vol_rows.items()
                    if bucket_start <= (datetime.strptime(str(d_key), "%Y-%m-%d").date() if isinstance(d_key, str) else d_key) <= bucket_end
                )
                content_volume.append({
                    "name": bucket_start.strftime("%b %d"),
                    "value": count,
                })
        else:
            # 90d - group by month
            for i in range(3, -1, -1):
                month_date = (now - timedelta(days=i * 30)).date()
                m_str = month_date.strftime("%Y-%m")
                count = sum(
                    cnt for d_key, cnt in daily_vol_rows.items()
                    if str(d_key).startswith(m_str)
                )
                content_volume.append({
                    "name": month_date.strftime("%b %Y"),
                    "value": count,
                })

        # Uploads vs Published comparison
        upload_stmt = (
            select(func.count())
            .select_from(ContentItem)
            .where(
                ContentItem.owner_id == owner_id,
                ContentItem.status == ContentStatus.UPLOADED,
                ContentItem.created_at >= start_date,
            )
        )
        total_uploads = (await self.db.execute(upload_stmt)).scalar_one() or 0

        # Build 4-week comparison
        uploads_vs_published = []
        for week_idx in range(4):
            w_start = start_date + timedelta(days=week_idx * (days / 4))
            w_end = start_date + timedelta(days=(week_idx + 1) * (days / 4))
            w_upload_stmt = select(func.count()).select_from(ContentItem).where(
                ContentItem.owner_id == owner_id,
                ContentItem.status == ContentStatus.UPLOADED,
                ContentItem.created_at >= w_start,
                ContentItem.created_at < w_end,
            )
            w_uploads = (await self.db.execute(w_upload_stmt)).scalar_one() or 0
            # Published to connected platforms: 0 if no platforms connected
            uploads_vs_published.append({
                "name": f"Week {week_idx + 1}",
                "uploads": w_uploads,
                "published": 0,
            })

        # Content Type Breakdown
        content_type_breakdown = [
            {"name": "Video", "value": videos_count_period},
            {"name": "Image", "value": images_count_period},
            {"name": "Text", "value": text_count_period},
        ]

        # Overall lifetime counts
        total_content = await self.content.count(owner_id=owner_id)
        status_counts = await self.generations.status_counts(owner_id)
        type_counts = await self.generations.type_counts(owner_id)
        total_generations = sum(status_counts.values())
        completed = status_counts.get(GenerationStatus.COMPLETED.value, 0)
        failed = status_counts.get(GenerationStatus.FAILED.value, 0)
        processing = status_counts.get(GenerationStatus.PROCESSING.value, 0) + status_counts.get(
            GenerationStatus.QUEUED.value, 0
        )
        success_rate = round((completed / total_generations) * 100, 1) if total_generations else 0.0

        total_exports = (
            await self.db.execute(
                select(func.count()).select_from(ExportRecord).where(ExportRecord.owner_id == owner_id)
            )
        ).scalar_one()

        storage_bytes = await self.content.total_storage_bytes(owner_id)
        platform_counts = await self.content.platform_breakdown(owner_id)
        total_platform_hits = sum(platform_counts.values()) or 1
        breakdown = [
            PlatformBreakdown(platform=p, count=c, percentage=round((c / total_platform_hits) * 100, 1))
            for p, c in sorted(platform_counts.items(), key=lambda kv: -kv[1])
        ]

        return AnalyticsOverviewResponse(
            total_content_items=total_content,
            total_generations=total_generations,
            total_exports=total_exports,
            processing_jobs=processing,
            completed_jobs=completed,
            failed_jobs=failed,
            success_rate=success_rate,
            storage_used_mb=round(storage_bytes / (1024 * 1024), 2),
            platform_breakdown=breakdown,
            generation_type_breakdown=type_counts,
            date_range=range_key,
            total_content_period=total_content_period,
            videos_count_period=videos_count_period,
            images_count_period=images_count_period,
            text_count_period=text_count_period,
            social_platforms_connected=False,
            social_analytics_message="Connect a platform to view performance analytics",
            content_volume=content_volume,
            uploads_vs_published=uploads_vs_published,
            content_type_breakdown=content_type_breakdown,
            platform_performance=[],
        )

    async def usage(self, owner_id: uuid.UUID, range_key: str) -> AnalyticsUsageResponse:
        days = _RANGE_DAYS.get(range_key, 30)
        start_date = date.today() - timedelta(days=days - 1)

        upload_rows = await self._daily_counts(ContentItem, ContentItem.owner_id, owner_id, start_date)
        gen_rows = await self._daily_counts(GenerationJob, GenerationJob.owner_id, owner_id, start_date)
        export_rows = await self._daily_counts(ExportRecord, ExportRecord.owner_id, owner_id, start_date)

        series = []
        for i in range(days):
            d = start_date + timedelta(days=i)
            series.append(
                UsageDataPoint(
                    date=d,
                    uploads=upload_rows.get(d, 0),
                    generations=gen_rows.get(d, 0),
                    exports=export_rows.get(d, 0),
                )
            )
        return AnalyticsUsageResponse(range=range_key, series=series)

    async def _daily_counts(self, model, owner_col, owner_id: uuid.UUID, start_date: date) -> dict[date, int]:
        stmt = (
            select(func.date(model.created_at), func.count())
            .where(owner_col == owner_id, model.created_at >= start_date)
            .group_by(func.date(model.created_at))
        )
        result = await self.db.execute(stmt)
        return {row[0]: row[1] for row in result.all()}
