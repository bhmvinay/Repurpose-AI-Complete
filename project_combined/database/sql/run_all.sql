-- =============================================================================
-- Convenience runner for a fresh database. Prefer applying each numbered
-- migration individually in CI/CD (each is independently transactional).
--
-- Usage:
--   psql "$DATABASE_URL" -f sql/run_all.sql
-- =============================================================================
\echo 'Applying 001_extensions_and_enums.sql'
\i 001_extensions_and_enums.sql
\echo 'Applying 002_identity_and_access.sql'
\i 002_identity_and_access.sql
\echo 'Applying 003_projects_and_uploads.sql'
\i 003_projects_and_uploads.sql
\echo 'Applying 004_generated_content.sql'
\i 004_generated_content.sql
\echo 'Applying 005_billing.sql'
\i 005_billing.sql
\echo 'Applying 006_engagement.sql'
\i 006_engagement.sql
\echo 'Applying 007_security_and_audit.sql'
\i 007_security_and_audit.sql
\echo 'Applying 008_audit_triggers.sql'
\i 008_audit_triggers.sql
\echo 'Applying 009_additional_indexes.sql'
\i 009_additional_indexes.sql
\echo 'All migrations applied successfully.'
