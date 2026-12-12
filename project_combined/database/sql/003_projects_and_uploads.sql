-- =============================================================================
-- Migration: 003_projects_and_uploads.sql
-- Tables:    projects, project_collaborators (M2M), uploads
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- projects
-- One-to-Many: users(owner) -> projects
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS projects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    slug            VARCHAR(255) NOT NULL,
    status          project_status_t NOT NULL DEFAULT 'active',
    settings        JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    deleted_at      TIMESTAMPTZ,

    CONSTRAINT uq_projects_owner_slug UNIQUE (owner_id, slug),
    CONSTRAINT ck_projects_name_not_blank CHECK (btrim(name) <> '')
);

CREATE TRIGGER trg_projects_updated_at
    BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX IF NOT EXISTS ix_projects_owner_id ON projects (owner_id) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS ix_projects_settings_gin ON projects USING GIN (settings);

-- ---------------------------------------------------------------------------
-- project_collaborators  (Many-to-Many: projects <-> users, with role attribute)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS project_collaborators (
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role            collaborator_role_t NOT NULL DEFAULT 'viewer',
    invited_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    accepted_at     TIMESTAMPTZ,

    PRIMARY KEY (project_id, user_id)
);

CREATE INDEX IF NOT EXISTS ix_project_collaborators_user_id ON project_collaborators (user_id);

-- ---------------------------------------------------------------------------
-- uploads
-- One-to-Many: projects -> uploads, users -> uploads
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS uploads (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    original_filename   VARCHAR(500) NOT NULL,
    storage_path        VARCHAR(1024) NOT NULL,
    mime_type           VARCHAR(150) NOT NULL,
    file_size_bytes     BIGINT NOT NULL,
    duration_seconds    NUMERIC(10, 2),
    status              upload_status_t NOT NULL DEFAULT 'uploaded',
    metadata            JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    deleted_at          TIMESTAMPTZ,

    CONSTRAINT ck_uploads_file_size_positive CHECK (file_size_bytes > 0),
    CONSTRAINT ck_uploads_duration_nonnegative CHECK (duration_seconds IS NULL OR duration_seconds >= 0)
);

CREATE TRIGGER trg_uploads_updated_at
    BEFORE UPDATE ON uploads
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX IF NOT EXISTS ix_uploads_project_id ON uploads (project_id) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS ix_uploads_user_id ON uploads (user_id);
CREATE INDEX IF NOT EXISTS ix_uploads_status ON uploads (status) WHERE status IN ('processing', 'uploaded');
CREATE INDEX IF NOT EXISTS ix_uploads_metadata_gin ON uploads USING GIN (metadata);

COMMIT;
