"""
Import every model module here so `Base.metadata` is fully populated
before Alembic's `--autogenerate` (or `Base.metadata.create_all`) runs.
"""
from app.db.base_class import Base  # noqa: F401
from app.models.activity_log import ActivityLog  # noqa: F401
from app.models.content import (  # noqa: F401
    ContentItem,
    ExportRecord,
    GenerationJob,
    Template,
)
from app.models.notification import Notification  # noqa: F401
from app.models.user import RefreshToken, User  # noqa: F401
from app.models.video_project import VideoProject  # noqa: F401

__all__ = [
    "Base",
    "User",
    "RefreshToken",
    "ContentItem",
    "GenerationJob",
    "ExportRecord",
    "Template",
    "Notification",
    "ActivityLog",
    "VideoProject",
]
