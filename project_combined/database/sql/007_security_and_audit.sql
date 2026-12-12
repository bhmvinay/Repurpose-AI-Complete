-- =============================================================================
-- Migration: 007_security_and_audit.sql
-- Tables:    api_keys, sessions, tokens, activity_logs, audit_logs
--
-- Security note: never store raw secrets. api_keys/tokens/sessions store a
-- SHA-256 hash (or bcrypt hash) of the credential plus a short, non-secret
-- prefix for display/lookup ("rpa_live_ab12...") -- the same pattern GitHub
-- and Stripe use for API keys.
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- api_keys
-- One-to-Many: users -> api_keys
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS api_keys (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    key_prefix      VARCHAR(20) NOT NULL,          -- e.g. 'rpa_live_ab12' -- safe to display
    key_hash        VARCHAR(255) NOT NULL,         -- SHA-256 of the full secret
    scopes          TEXT[] NOT NULL DEFAULT '{}',
    last_used_at    TIMESTAMPTZ,
    expires_at      TIMESTAMPTZ,
    revoked         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_api_keys_key_hash UNIQUE (key_hash)
);

CREATE INDEX IF NOT EXISTS ix_api_keys_user_id ON api_keys (user_id) WHERE revoked = FALSE;

-- ---------------------------------------------------------------------------
-- sessions
-- One-to-Many: users -> sessions
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sessions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_token   VARCHAR(255) NOT NULL,          -- hash of the session/refresh cookie value
    ip_address      INET,
    user_agent      VARCHAR(500),
    expires_at      TIMESTAMPTZ NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    revoked_at      TIMESTAMPTZ,

    CONSTRAINT uq_sessions_session_token UNIQUE (session_token)
);

CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions (user_id) WHERE revoked_at IS NULL;
CREATE INDEX IF NOT EXISTS ix_sessions_expires_at ON sessions (expires_at);

-- ---------------------------------------------------------------------------
-- tokens  (password reset / email verification / invite / refresh)
-- One-to-Many: users -> tokens
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tokens (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_type      token_type_t NOT NULL,
    token_hash      VARCHAR(255) NOT NULL,
    expires_at      TIMESTAMPTZ NOT NULL,
    used            BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_tokens_token_hash UNIQUE (token_hash)
);

CREATE INDEX IF NOT EXISTS ix_tokens_user_type ON tokens (user_id, token_type) WHERE used = FALSE;

-- ---------------------------------------------------------------------------
-- activity_logs
-- One-to-Many: users -> activity_logs
-- High write volume, append-only, queried mostly by user_id + time range.
-- Partitioned monthly (see docs/06-scalability-best-practices.md) once
-- volume warrants it; kept unpartitioned here for a clean initial migration.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activity_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    action          VARCHAR(100) NOT NULL,          -- 'auth.login' | 'content.upload' | ...
    resource_type   VARCHAR(100),
    resource_id     UUID,
    ip_address      INET,
    user_agent      VARCHAR(500),
    metadata        JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX IF NOT EXISTS ix_activity_logs_user_created ON activity_logs (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_activity_logs_action ON activity_logs (action, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_activity_logs_resource ON activity_logs (resource_type, resource_id);

-- ---------------------------------------------------------------------------
-- audit_logs
-- Immutable, system-of-record for compliance: what changed, who changed it,
-- before/after values. Populated by the generic trigger in
-- 009_triggers_functions.sql attached to sensitive tables (users, roles,
-- subscriptions, payments, api_keys).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_user_id   UUID REFERENCES users(id) ON DELETE SET NULL,
    table_name      VARCHAR(100) NOT NULL,
    record_id       UUID NOT NULL,
    operation       audit_operation_t NOT NULL,
    old_values      JSONB,
    new_values      JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX IF NOT EXISTS ix_audit_logs_table_record ON audit_logs (table_name, record_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_actor ON audit_logs (actor_user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs (created_at DESC);

-- Revoke UPDATE/DELETE at the role level in production (audit_logs must be
-- append-only). Example (adjust role name to your app's DB user):
-- REVOKE UPDATE, DELETE ON audit_logs FROM app_user;

COMMIT;
