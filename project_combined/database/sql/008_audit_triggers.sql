-- =============================================================================
-- Migration: 008_audit_triggers.sql
-- Purpose:   Generic row-level audit trigger, attached to every table whose
--            changes must be provably traceable (identity, billing, secrets).
-- =============================================================================

BEGIN;

CREATE OR REPLACE FUNCTION audit_row_change()
RETURNS TRIGGER AS $$
DECLARE
    v_actor UUID;
BEGIN
    -- Sessions run under the app's DB role can SET LOCAL app.current_user_id
    -- at the start of each request/transaction; falls back to NULL for
    -- migrations, seed scripts, and background jobs with no human actor.
    BEGIN
        v_actor := current_setting('app.current_user_id', true)::UUID;
    EXCEPTION WHEN OTHERS THEN
        v_actor := NULL;
    END;

    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_logs (actor_user_id, table_name, record_id, operation, old_values, new_values)
        VALUES (v_actor, TG_TABLE_NAME, NEW.id, 'INSERT', NULL, to_jsonb(NEW));
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_logs (actor_user_id, table_name, record_id, operation, old_values, new_values)
        VALUES (v_actor, TG_TABLE_NAME, NEW.id, 'UPDATE', to_jsonb(OLD), to_jsonb(NEW));
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit_logs (actor_user_id, table_name, record_id, operation, old_values, new_values)
        VALUES (v_actor, TG_TABLE_NAME, OLD.id, 'DELETE', to_jsonb(OLD), NULL);
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Attach to sensitive tables only -- auditing every table (e.g. high-churn
-- analytics) would double write amplification for little compliance value.
CREATE TRIGGER trg_audit_users
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION audit_row_change();

-- Note: user_roles/role_permissions are pure join tables with a composite
-- PK and no surrogate `id` column, so the generic trigger (which assumes
-- NEW.id/OLD.id) does not apply to them directly. Role *assignment* changes
-- are still traceable via the application-level activity_logs entry written
-- alongside each assign/revoke call (action = 'user.role_assigned', etc.).

CREATE TRIGGER trg_audit_subscriptions
    AFTER INSERT OR UPDATE OR DELETE ON subscriptions
    FOR EACH ROW EXECUTE FUNCTION audit_row_change();

CREATE TRIGGER trg_audit_payments
    AFTER INSERT OR UPDATE ON payments
    FOR EACH ROW EXECUTE FUNCTION audit_row_change();

CREATE TRIGGER trg_audit_api_keys
    AFTER INSERT OR UPDATE OR DELETE ON api_keys
    FOR EACH ROW EXECUTE FUNCTION audit_row_change();

COMMIT;
