"""
Application entrypoint. Wires together configuration, logging, database,
Redis-backed rate limiting, CORS, static file serving for local uploads,
global exception handlers, and the versioned API router.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import event
from app.db.base_class import Base
from app.db.session import async_engine
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.middleware.exception_handlers import register_exception_handlers
from app.middleware.logging_middleware import RequestIDMiddleware, RequestLoggingMiddleware
from app.middleware.rate_limit import close_rate_limiter, init_rate_limiter

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.APP_ENV == "local":
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    logger.info("application_startup", env=settings.APP_ENV)
    await init_rate_limiter()
    yield
    await close_rate_limiter()
    logger.info("application_shutdown")


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Production-ready backend for an AI-powered content repurposing "
        "platform: upload once, generate transcripts, summaries, captions, "
        "hashtags, translations, blog posts, social posts and videos."
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# --- Middleware (order matters: added last runs first on the way in) ---
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

register_exception_handlers(app)

# Serve locally-stored uploads/exports (no-op when STORAGE_BACKEND=s3).
app.mount("/media", StaticFiles(directory=settings.UPLOAD_DIR, check_dir=False), name="media")

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}


@app.get("/", tags=["Health"])
async def root():
    return {
        "message": f"{settings.APP_NAME} is running.",
        "docs": "/api/docs",
        "health": "/health",
    }
