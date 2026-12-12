"""Extend generation_type enum with the new AI engine feature types.

Adds: keywords, seo, grammar, email, linkedin_post, instagram_caption,
twitter_thread, facebook_post, youtube_description, video_script, image,
quality_score, similarity_score, sentiment.

Revision ID: 0002_extend_generation_type
Revises: 0001_initial
Create Date: 2026-09-06
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "0002_extend_generation_type"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

NEW_VALUES = [
    "keywords", "seo", "grammar", "email", "linkedin_post", "instagram_caption",
    "twitter_thread", "facebook_post", "youtube_description", "video_script",
    "image", "quality_score", "similarity_score", "sentiment",
]


def upgrade() -> None:
    # ALTER TYPE ... ADD VALUE cannot run inside a transaction block in
    # Postgres < 12; Alembic's default migration context handles this via
    # autocommit for DDL, so each value is added individually.
    for value in NEW_VALUES:
        op.execute(f"ALTER TYPE generation_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    # Postgres does not support removing enum values directly. Rebuilding
    # the type (renaming, recreating with the original value set, casting
    # every dependent column, dropping the renamed type) is disruptive and
    # only worth doing as a deliberate, data-aware operation -- so this
    # downgrade is intentionally a no-op with an explicit warning rather
    # than silently rewriting production data.
    raise NotImplementedError(
        "Downgrading generation_type is not supported automatically -- "
        "removing enum values requires a manual, data-aware migration."
    )
