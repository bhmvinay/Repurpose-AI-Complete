-- =============================================================================
-- Migration: 002_identity_and_access.sql
-- Tables:    users, roles, permissions, user_roles (M2M), role_permissions (M2M)
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email               CITEXT NOT NULL,
    password_hash       VARCHAR(255),                 -- NULL for OAuth-only accounts
    full_name           VARCHAR(255) NOT NULL,
    avatar_url          VARCHAR(1024),
    auth_provider       auth_provider_t NOT NULL DEFAULT 'local',
    oauth_id            VARCHAR(255),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    last_login_at       TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    deleted_at          TIMESTAMPTZ,                  -- soft delete

    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT ck_users_password_or_oauth
        CHECK (password_hash IS NOT NULL OR auth_provider <> 'local'),
    CONSTRAINT ck_users_oauth_id_present
        CHECK (auth_provider = 'local' OR oauth_id IS NOT NULL)
);

COMMENT ON TABLE users IS 'Platform accounts. Soft-deleted via deleted_at to preserve FK history in billing/audit tables.';
COMMENT ON COLUMN users.email IS 'CITEXT: case-insensitive uniqueness/lookup without LOWER() everywhere.';

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Partial index: the overwhelming majority of queries filter to active,
-- non-deleted users -- keep the hot index small.
CREATE INDEX IF NOT EXISTS ix_users_active_lookup
    ON users (email) WHERE deleted_at IS NULL AND is_active = TRUE;
CREATE INDEX IF NOT EXISTS ix_users_created_at ON users (created_at DESC);

-- ---------------------------------------------------------------------------
-- roles
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS roles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(50) NOT NULL,
    description     VARCHAR(500),
    is_system_role  BOOLEAN NOT NULL DEFAULT FALSE,   -- seeded roles: cannot be deleted via API
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_roles_name UNIQUE (name)
);

-- ---------------------------------------------------------------------------
-- permissions
-- Modeled as resource + action so new permissions are additive rows, not
-- schema changes (e.g. resource='projects', action='delete').
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS permissions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code            VARCHAR(100) NOT NULL,            -- e.g. 'projects.delete'
    resource        VARCHAR(50) NOT NULL,
    action          VARCHAR(50) NOT NULL,
    description     VARCHAR(500),

    CONSTRAINT uq_permissions_code UNIQUE (code),
    CONSTRAINT uq_permissions_resource_action UNIQUE (resource, action)
);

-- ---------------------------------------------------------------------------
-- user_roles  (Many-to-Many: users <-> roles)
-- Composite PK doubles as the natural uniqueness constraint -- no surrogate
-- key needed on pure join tables with no attributes of their own beyond
-- metadata.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_roles (
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id         UUID NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
    assigned_at     TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    assigned_by     UUID REFERENCES users(id) ON DELETE SET NULL,

    PRIMARY KEY (user_id, role_id)
);

CREATE INDEX IF NOT EXISTS ix_user_roles_role_id ON user_roles (role_id);

-- ---------------------------------------------------------------------------
-- role_permissions  (Many-to-Many: roles <-> permissions)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS role_permissions (
    role_id         UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id   UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,

    PRIMARY KEY (role_id, permission_id)
);

CREATE INDEX IF NOT EXISTS ix_role_permissions_permission_id ON role_permissions (permission_id);

-- ---------------------------------------------------------------------------
-- Seed the three baseline roles + a starter permission set (idempotent).
-- ---------------------------------------------------------------------------
INSERT INTO roles (name, description, is_system_role) VALUES
    ('admin',   'Full platform access, including billing and user management.', TRUE),
    ('manager', 'Team/project management without platform-wide billing access.', TRUE),
    ('member',  'Standard content-creation access within assigned projects.', TRUE)
ON CONFLICT (name) DO NOTHING;

INSERT INTO permissions (code, resource, action, description) VALUES
    ('users.manage',        'users',        'manage', 'Create, update, deactivate any user'),
    ('projects.create',     'projects',     'create', 'Create new projects'),
    ('projects.delete',     'projects',     'delete', 'Delete any project'),
    ('content.generate',    'content',      'generate','Trigger AI content generation'),
    ('content.export',      'content',      'export', 'Export generated content'),
    ('billing.manage',      'billing',      'manage', 'Manage subscriptions and view invoices'),
    ('templates.publish',   'templates',    'publish','Publish templates as public/shared')
ON CONFLICT (code) DO NOTHING;

COMMIT;
