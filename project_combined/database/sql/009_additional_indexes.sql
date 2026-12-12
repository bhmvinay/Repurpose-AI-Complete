-- =============================================================================
-- Migration: 009_additional_indexes.sql
-- Purpose:   Cross-table / query-pattern-driven indexes that don't belong
--            naturally inside a single table's own migration file.
--            Add CONCURRENTLY in production to avoid locking writes; kept
--            plain here so this file also works inside a single transaction
--            for fresh database bootstraps.
-- =============================================================================

BEGIN;

-- Full-text search across project names (frontend project switcher).
CREATE INDEX IF NOT EXISTS ix_projects_name_trgm
    ON projects USING GIN (name gin_trgm_ops);

-- Full-text search across template name + description (template gallery).
CREATE INDEX IF NOT EXISTS ix_templates_name_trgm
    ON templates USING GIN ((name || ' ' || COALESCE(description, '')) gin_trgm_ops);

-- Covering index for the "dashboard: my recent completed content" query
-- (avoids a heap fetch for the common list view).
CREATE INDEX IF NOT EXISTS ix_generated_content_dashboard
    ON generated_content (user_id, status, created_at DESC)
    INCLUDE (content_type, upload_id);

-- Speeds up "does this user have an unexpired, unused token of type X" checks
-- performed on every password-reset/email-verify request.
CREATE INDEX IF NOT EXISTS ix_tokens_user_type_unused_unexpired
    ON tokens (user_id, token_type, expires_at) WHERE used = FALSE;

-- Billing dashboards frequently aggregate payments by day across all users.
CREATE INDEX IF NOT EXISTS ix_payments_created_at_status
    ON payments (created_at DESC, status);

COMMIT;
