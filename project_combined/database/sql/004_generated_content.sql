-- =============================================================================
-- Migration: 004_generated_content.sql
-- Tables:    templates, generated_content, captions, summaries, hashtags,
--            videos, images, audio
--
-- Design note (supertype/subtype pattern):
--   `generated_content` holds every field common to all AI outputs
--   (job status, provider, tokens, timing). Each concrete output type gets
--   its own narrow table with a UNIQUE FK back to generated_content --
--   modeled as One-to-One. This keeps `generated_content` a clean,
--   uniformly-indexable job-tracking table (what powers /history and
--   /analytics) while each subtype table only carries its own columns
--   (no giant sparse table with 20 nullable columns for 6 unrelated types).
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- templates
-- One-to-Many: users(author, optional) -> templates
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS templates (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_by      UUID REFERENCES users(id) ON DELETE SET NULL,  -- NULL = system template
    name            VARCHAR(255) NOT NULL,
    category        VARCHAR(100) NOT NULL,
    description     VARCHAR(1000),
    prompt_template TEXT NOT NULL,
    is_public       BOOLEAN NOT NULL DEFAULT FALSE,
    uses_count      BIGINT NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT ck_templates_uses_count_nonnegative CHECK (uses_count >= 0)
);

CREATE TRIGGER trg_templates_updated_at
    BEFORE UPDATE ON templates
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX IF NOT EXISTS ix_templates_category ON templates (category);
CREATE INDEX IF NOT EXISTS ix_templates_public_by_uses
    ON templates (uses_count DESC) WHERE is_public = TRUE;

-- ---------------------------------------------------------------------------
-- generated_content  (supertype: one row per AI job, of any content_type)
-- One-to-Many: uploads -> generated_content, users -> generated_content
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS generated_content (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    upload_id       UUID NOT NULL REFERENCES uploads(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    template_id     UUID REFERENCES templates(id) ON DELETE SET NULL,
    content_type    content_type_t NOT NULL,
    status          generation_status_t NOT NULL DEFAULT 'pending',
    ai_provider     VARCHAR(50),
    ai_model        VARCHAR(100),
    tokens_used     INTEGER,
    processing_ms   INTEGER,
    error_message   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT ck_generated_content_tokens_nonnegative CHECK (tokens_used IS NULL OR tokens_used >= 0),
    CONSTRAINT ck_generated_content_processing_nonnegative CHECK (processing_ms IS NULL OR processing_ms >= 0)
);

CREATE TRIGGER trg_generated_content_updated_at
    BEFORE UPDATE ON generated_content
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX IF NOT EXISTS ix_generated_content_upload_id ON generated_content (upload_id);
CREATE INDEX IF NOT EXISTS ix_generated_content_user_created
    ON generated_content (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_generated_content_status
    ON generated_content (status) WHERE status IN ('pending', 'queued', 'processing');
-- Composite index accelerates "type breakdown per user" analytics queries.
CREATE INDEX IF NOT EXISTS ix_generated_content_user_type ON generated_content (user_id, content_type);

-- ---------------------------------------------------------------------------
-- captions  (1:1 with generated_content WHERE content_type = 'caption')
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS captions (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generated_content_id    UUID NOT NULL UNIQUE REFERENCES generated_content(id) ON DELETE CASCADE,
    platform                VARCHAR(50) NOT NULL,
    caption_text            TEXT NOT NULL,
    tone                    VARCHAR(50),

    CONSTRAINT ck_captions_text_not_blank CHECK (btrim(caption_text) <> '')
);

CREATE INDEX IF NOT EXISTS ix_captions_platform ON captions (platform);

-- ---------------------------------------------------------------------------
-- summaries  (1:1)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS summaries (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generated_content_id    UUID NOT NULL UNIQUE REFERENCES generated_content(id) ON DELETE CASCADE,
    summary_text            TEXT NOT NULL,
    style                   VARCHAR(50) NOT NULL DEFAULT 'concise',
    word_count              INTEGER,

    CONSTRAINT ck_summaries_word_count_nonnegative CHECK (word_count IS NULL OR word_count >= 0)
);

-- ---------------------------------------------------------------------------
-- hashtags  (1:1)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS hashtags (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generated_content_id    UUID NOT NULL UNIQUE REFERENCES generated_content(id) ON DELETE CASCADE,
    platform                VARCHAR(50) NOT NULL,
    tags                    TEXT[] NOT NULL DEFAULT '{}'
);

-- GIN index enables fast "which content used #hashtag" lookups.
CREATE INDEX IF NOT EXISTS ix_hashtags_tags_gin ON hashtags USING GIN (tags);

-- ---------------------------------------------------------------------------
-- videos  (1:1)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS videos (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generated_content_id    UUID NOT NULL UNIQUE REFERENCES generated_content(id) ON DELETE CASCADE,
    storage_path            VARCHAR(1024) NOT NULL,
    thumbnail_path          VARCHAR(1024),
    aspect_ratio            VARCHAR(10) NOT NULL DEFAULT '9:16',
    duration_seconds        NUMERIC(10, 2) NOT NULL,
    resolution              VARCHAR(20),

    CONSTRAINT ck_videos_duration_positive CHECK (duration_seconds > 0)
);

-- ---------------------------------------------------------------------------
-- images  (1:1)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS images (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generated_content_id    UUID NOT NULL UNIQUE REFERENCES generated_content(id) ON DELETE CASCADE,
    storage_path            VARCHAR(1024) NOT NULL,
    width_px                INTEGER NOT NULL,
    height_px               INTEGER NOT NULL,
    format                  VARCHAR(10) NOT NULL DEFAULT 'png',

    CONSTRAINT ck_images_dimensions_positive CHECK (width_px > 0 AND height_px > 0)
);

-- ---------------------------------------------------------------------------
-- audio  (1:1)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audio (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generated_content_id    UUID NOT NULL UNIQUE REFERENCES generated_content(id) ON DELETE CASCADE,
    storage_path            VARCHAR(1024) NOT NULL,
    duration_seconds        NUMERIC(10, 2) NOT NULL,
    voice                   VARCHAR(100),
    format                  VARCHAR(10) NOT NULL DEFAULT 'mp3',

    CONSTRAINT ck_audio_duration_positive CHECK (duration_seconds > 0)
);

COMMIT;
