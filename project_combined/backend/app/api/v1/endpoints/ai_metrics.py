"""
Admin-only observability + evaluation endpoints for the self-hosted AI
engine: rolling per-pipeline latency (p50/p95/avg) and an on-demand
generative-quality report (ROUGE/BLEU/cosine similarity) for a
candidate/reference pair, used to regression-test prompt or model changes.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import require_role
from app.models.user import User, UserRole
from app.schemas.common import ResponseEnvelope

router = APIRouter(prefix="/ai/metrics", tags=["AI Engine Metrics"])


class GenerativeEvalRequest(BaseModel):
    candidate: str = Field(min_length=1)
    reference: str = Field(min_length=1)


@router.get("/latency", response_model=ResponseEnvelope[dict])
async def latency_report(current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.MANAGER))):
    from app.ai_engine.evaluation.metrics import latency_tracker

    return ResponseEnvelope(message="Rolling AI pipeline latency (ms).", data=latency_tracker.report())


@router.post("/evaluate", response_model=ResponseEnvelope[dict])
async def evaluate_generative_pair(
    payload: GenerativeEvalRequest,
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.MANAGER)),
):
    from app.ai_engine.evaluation.metrics import generative_report

    report = generative_report(payload.candidate, payload.reference)
    return ResponseEnvelope(message="Generative quality report.", data=report)
