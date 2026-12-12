from datetime import date
from typing import Optional

from pydantic import BaseModel


class UsageDataPoint(BaseModel):
    date: date
    uploads: int
    generations: int
    exports: int


class PlatformBreakdown(BaseModel):
    platform: str
    count: int
    percentage: float


class AnalyticsOverviewResponse(BaseModel):
    total_content_items: int
    total_generations: int
    total_exports: int
    processing_jobs: int
    completed_jobs: int
    failed_jobs: int
    success_rate: float
    storage_used_mb: float
    platform_breakdown: list[PlatformBreakdown]
    generation_type_breakdown: dict[str, int]
    date_range: str = "30d"
    total_content_period: int = 0
    videos_count_period: int = 0
    images_count_period: int = 0
    text_count_period: int = 0
    social_platforms_connected: bool = False
    social_analytics_message: str = "Connect a platform to view performance analytics"
    content_volume: list[dict] = []
    uploads_vs_published: list[dict] = []
    content_type_breakdown: list[dict] = []
    platform_performance: list[dict] = []


class AnalyticsUsageResponse(BaseModel):
    range: str
    series: list[UsageDataPoint]


class DashboardStatsResponse(BaseModel):
    content_generated: int = 0
    videos_generated: int = 0
    images_generated: int = 0
    storage_used_bytes: int = 0
    storage_used_formatted: str = "0 MB"
    credits_remaining: Optional[int] = None
    avg_processing_time_seconds: Optional[float] = None
    content_quality_score: Optional[float] = None
    total_content: int = 0
    active_jobs: int = 0
    completed_today: int = 0
    total_exports: int = 0
    weekly_data: list[dict] = []
    platform_split: list[dict] = []
    recent_content: list[dict] = []
    recent_activity: list[dict] = []
    quick_stats: dict = {}
