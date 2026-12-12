-- =============================================================================
-- Migration: 006_engagement.sql
-- Tables:    notifications, feedback, analytics
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- notifications
-- One-to-Many: users -> notifications
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type            notification_type_t NOT NULL DEFAULT 'system',
    title           VARCHAR(255) NOT NULL,
    message         TEXT NOT NULL,
    is_read         BOOLEAN NOT NULL DEFAULT FALSE,
    payload         JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX IF NOT EXISTS ix_notifications_user_unread
    ON notifications (user_id, created_at DESC) WHERE is_read = FALSE;

-- ---------------------------------------------------------------------------
-- feedback
-- One-to-Many: users -> feedback, generated_content -> feedback
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS feedback (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    generated_content_id    UUID REFERENCES generated_content(id) ON DELETE CASCADE,
    rating                  SMALLINT,
    comment                 TEXT,
    category                VARCHAR(50) NOT NULL DEFAULT 'general',  -- 'bug' | 'feature_request' | 'quality' | 'general'
    created_at              TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT ck_feedback_rating_range CHECK (rating IS NULL OR rating BETWEEN 1 AND 5)
);

CREATE INDEX IF NOT EXISTS ix_feedback_generated_content_id ON feedback (generated_content_id);
CREATE INDEX IF NOT EXISTS ix_feedback_category ON feedback (category);

-- ---------------------------------------------------------------------------
-- analytics
-- One-to-Many: users -> analytics, projects -> analytics, generated_content -> analytics
--
-- Modeled as a narrow fact table (metric_name/metric_value/dimensions)
-- rather than dozens of dedicated counter columns, so new metrics never
-- require a migration. Expect high write volume -- see docs/06 for the
-- monthly range-partitioning plan applied to this table.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics (
    id                      UUID NOT NULL DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id              UUID REFERENCES projects(id) ON DELETE CASCADE,
    generated_content_id    UUID REFERENCES generated_content(id) ON DELETE SET NULL,
    metric_name             VARCHAR(100) NOT NULL,     -- 'upload_created' | 'export_completed' | 'job_success' ...
    metric_value            NUMERIC(18, 4) NOT NULL DEFAULT 1,
    dimensions              JSONB NOT NULL DEFAULT '{}'::JSONB,
    event_date              DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    PRIMARY KEY (id, event_date)   -- partition key must be part of the PK
) PARTITION BY RANGE (event_date);

-- Default catch-all partition + first few months. Automate creation going
-- forward with pg_partman or a scheduled job (see docs/06).
CREATE TABLE IF NOT EXISTS analytics_default PARTITION OF analytics DEFAULT;
CREATE TABLE IF NOT EXISTS analytics_2026_01 PARTITION OF analytics
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TABLE IF NOT EXISTS analytics_2026_02 PARTITION OF analytics
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
CREATE TABLE IF NOT EXISTS analytics_2026_03 PARTITION OF analytics
    FOR VALUES FROM ('2026-03-01') TO ('2026-04-01');

CREATE INDEX IF NOT EXISTS ix_analytics_user_date ON analytics (user_id, event_date DESC);
CREATE INDEX IF NOT EXISTS ix_analytics_project_date ON analytics (project_id, event_date DESC);
CREATE INDEX IF NOT EXISTS ix_analytics_metric_name ON analytics (metric_name, event_date DESC);
CREATE INDEX IF NOT EXISTS ix_analytics_dimensions_gin ON analytics USING GIN (dimensions);

COMMIT;
