import os
from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

def _resolve_sqlite_url(url: str) -> str:
    if not url.startswith("sqlite"):
        return url
    prefix, sep, path_part = url.partition(":///")
    if not path_part or os.path.isabs(path_part):
        return url
    backend_db = Path(__file__).resolve().parent.parent.parent / path_part.lstrip("./")
    if backend_db.exists():
        return f"{prefix}:///{backend_db.as_posix()}"
    return url

_async_db_url = _resolve_sqlite_url(settings.ASYNC_DATABASE_URL)
_sync_db_url = _resolve_sqlite_url(settings.DATABASE_URL)

_is_sqlite = _async_db_url.startswith("sqlite")

_async_kwargs = {"echo": False}
_sync_kwargs = {"echo": False}
if not _is_sqlite:
    _async_kwargs.update(pool_pre_ping=True, pool_size=20, max_overflow=10)
    _sync_kwargs.update(pool_pre_ping=True, pool_size=10, max_overflow=5)

async_engine = create_async_engine(_async_db_url, **_async_kwargs)
AsyncSessionLocal = async_sessionmaker(bind=async_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)

sync_engine = create_engine(_sync_db_url, **_sync_kwargs)
SyncSessionLocal = sessionmaker(bind=sync_engine, autoflush=False, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_sync_db() -> Session:
    return SyncSessionLocal()
