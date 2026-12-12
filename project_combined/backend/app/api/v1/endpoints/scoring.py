"""
Direct-response scoring endpoints: Content Quality Score, Similarity Score,
Sentiment Analysis. Unlike the other AI features, these don't derive from
an uploaded ContentItem and run fast enough (single forward pass, no
autoregressive generation) to answer synchronously instead of going through
the Celery `GenerationJob` queue -- so the response is the result itself,
not a job id to poll.

The blocking model call is offloaded via `app.ai_engine.async_utils.run_inference`
so it never runs directly on FastAPI's event loop thread.
"""
from fastapi import APIRouter, Depends

from app.ai_engine.async_utils import run_inference
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.generation import QualityScoreRequest, SentimentAnalysisRequest, SimilarityScoreRequest
from app.services.ai_provider import get_ai_provider

router = APIRouter(prefix="/scoring", tags=["Scoring"])


@router.post("/quality", response_model=ResponseEnvelope[dict])
async def quality_score(payload: QualityScoreRequest, current_user: User = Depends(get_current_user)):
    provider = get_ai_provider()
    result, latency_ms = await run_inference(provider.score_quality, payload.text, payload.source_text)
    return ResponseEnvelope(message="Content quality scored.", data={**result, "latency_ms": latency_ms})


@router.post("/similarity", response_model=ResponseEnvelope[dict])
async def similarity_score(payload: SimilarityScoreRequest, current_user: User = Depends(get_current_user)):
    provider = get_ai_provider()
    result, latency_ms = await run_inference(provider.score_similarity, payload.text_a, payload.text_b)
    return ResponseEnvelope(message="Similarity scored.", data={**result, "latency_ms": latency_ms})


@router.post("/sentiment", response_model=ResponseEnvelope[dict])
async def sentiment_analysis(payload: SentimentAnalysisRequest, current_user: User = Depends(get_current_user)):
    provider = get_ai_provider()
    result, latency_ms = await run_inference(provider.analyze_sentiment, payload.text)
    return ResponseEnvelope(message="Sentiment analyzed.", data={**result, "latency_ms": latency_ms})
