from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import DashboardStatsResponse
from app.schemas.common import ResponseEnvelope
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=ResponseEnvelope[DashboardStatsResponse])
async def get_dashboard(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    data = await DashboardService(db).get_stats(current_user.id)
    return ResponseEnvelope(data=data)
