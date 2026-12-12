-- =============================================================================
-- Migration: 001_extensions_and_enums.sql
-- Purpose:   Bootstrap extensions, enumerated types, and shared trigger
--            functions used by every subsequent migration.
-- Idempotent: safe to re-run (IF NOT EXISTS / OR REPLACE everywhere).
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- Extensions
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "pgcrypto";     -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "pg_trgm";      -- fuzzy/ILIKE search indexes
CREATE EXTENSION IF NOT EXISTS "btree_gin";    -- composite GIN indexes (enum + jsonb)
CREATE EXTENSION IF NOT EXISTS "citext";       -- case-insensitive email storage

-- ---------------------------------------------------------------------------
-- Enumerated types
-- (Enums are cheap to index/compare; use VARCHAR + CHECK instead only where
--  the value set changes often -- see notes in docs/01-schema-design.md.)
-- ---------------------------------------------------------------------------
DO $$ BEGIN
    CREATE TYPE auth_provider_t AS ENUM ('local', 'google', 'github');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE project_status_t AS ENUM ('active', 'archived', 'deleted');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE upload_status_t AS ENUM ('uploaded', 'processing', 'ready', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE content_type_t AS ENUM
        ('caption', 'summary', 'hashtags', 'video', 'image', 'audio', 'blog', 'social_post');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE generation_status_t AS ENUM ('pending', 'queued', 'processing', 'completed', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE subscription_status_t AS ENUM
        ('trialing', 'active', 'past_due', 'canceled', 'expired');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE invoice_status_t AS ENUM ('draft', 'open', 'paid', 'void', 'uncollectible');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE payment_status_t AS ENUM ('pending', 'succeeded', 'failed', 'refunded');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE notification_type_t AS ENUM
        ('job_completed', 'job_failed', 'billing', 'system', 'security', 'collaboration');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE token_type_t AS ENUM
        ('refresh', 'email_verify', 'password_reset', 'invite');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE collaborator_role_t AS ENUM ('viewer', 'editor', 'admin');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE audit_operation_t AS ENUM ('INSERT', 'UPDATE', 'DELETE');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ---------------------------------------------------------------------------
-- Shared trigger function: auto-maintain updated_at on every table that has
-- the column. Attached per-table in each migration (`CREATE TRIGGER ...`).
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = clock_timestamp();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMIT;
