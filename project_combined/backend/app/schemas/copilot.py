from typing import Optional
from pydantic import BaseModel


class ChatHistoryItem(BaseModel):
    sender: str  # "user" or "bot"
    text: str


class CopilotChatRequest(BaseModel):
    message: str
    history: list[ChatHistoryItem] = []


class CopilotChatResponse(BaseModel):
    reply: str
    provider: str
    success: bool
    error: Optional[str] = None
