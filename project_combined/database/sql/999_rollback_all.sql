-- =============================================================================
-- Rollback: 999_rollback_all.sql
-- Purpose:   Full teardown, in strict reverse-dependency order. Intended for
--            dev/staging resets, NOT for production (irreversible data loss).
-- =============================================================================

BEGIN;

DROP TABLE IF EXISTS audit_logs CASCADE;
DROP TABLE IF EXISTS activity_logs CASCADE;
DROP TABLE IF EXISTS tokens CASCADE;
DROP TABLE IF EXISTS sessions CASCADE;
DROP TABLE IF EXISTS api_keys CASCADE;

DROP TABLE IF EXISTS analytics CASCADE;   -- also drops all partitions
DROP TABLE IF EXISTS feedback CASCADE;
DROP TABLE IF EXISTS notifications CASCADE;

DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS invoices CASCADE;
DROP TABLE IF EXISTS subscriptions CASCADE;

DROP TABLE IF EXISTS audio CASCADE;
DROP TABLE IF EXISTS images CASCADE;
DROP TABLE IF EXISTS videos CASCADE;
DROP TABLE IF EXISTS hashtags CASCADE;
DROP TABLE IF EXISTS summaries CASCADE;
DROP TABLE IF EXISTS captions CASCADE;
DROP TABLE IF EXISTS generated_content CASCADE;
DROP TABLE IF EXISTS templates CASCADE;

DROP TABLE IF EXISTS uploads CASCADE;
DROP TABLE IF EXISTS project_collaborators CASCADE;
DROP TABLE IF EXISTS projects CASCADE;

DROP TABLE IF EXISTS role_permissions CASCADE;
DROP TABLE IF EXISTS user_roles CASCADE;
DROP TABLE IF EXISTS permissions CASCADE;
DROP TABLE IF EXISTS roles CASCADE;
DROP TABLE IF EXISTS users CASCADE;

DROP FUNCTION IF EXISTS audit_row_change() CASCADE;
DROP FUNCTION IF EXISTS set_updated_at() CASCADE;

DROP TYPE IF EXISTS audit_operation_t;
DROP TYPE IF EXISTS collaborator_role_t;
DROP TYPE IF EXISTS token_type_t;
DROP TYPE IF EXISTS notification_type_t;
DROP TYPE IF EXISTS payment_status_t;
DROP TYPE IF EXISTS invoice_status_t;
DROP TYPE IF EXISTS subscription_status_t;
DROP TYPE IF EXISTS generation_status_t;
DROP TYPE IF EXISTS content_type_t;
DROP TYPE IF EXISTS upload_status_t;
DROP TYPE IF EXISTS project_status_t;
DROP TYPE IF EXISTS auth_provider_t;

COMMIT;
