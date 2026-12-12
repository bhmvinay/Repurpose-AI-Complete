from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsOverviewResponse, AnalyticsUsageResponse
from app.schemas.common import ResponseEnvelope
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=ResponseEnvelope[AnalyticsOverviewResponse])
async def analytics_overview(
    range: str = Query(default="30d", pattern="^(7d|30d|90d)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data = await AnalyticsService(db).overview(current_user.id, range_key=range)
    return ResponseEnvelope(data=data)


@router.get("/usage", response_model=ResponseEnvelope[AnalyticsUsageResponse])
async def analytics_usage(
    range: str = Query(default="30d", pattern="^(7d|30d|90d)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data = await AnalyticsService(db).usage(current_user.id, range)
    return ResponseEnvelope(data=data)
