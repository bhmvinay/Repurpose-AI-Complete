from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.copilot import CopilotChatRequest, CopilotChatResponse
from app.services.copilot_service import CopilotService

router = APIRouter(prefix="/copilot", tags=["AI Copilot"])


@router.post("/chat", response_model=ResponseEnvelope[CopilotChatResponse])
async def copilot_chat(
    payload: CopilotChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Directly query the configured AI provider with grounded application context.
    Returns the real AI completion or a transparent, actionable error message.
    """
    service = CopilotService()
    res = await service.chat(payload.message, payload.history)
    return ResponseEnvelope(data=res)
