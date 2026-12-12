-- =============================================================================
-- Migration: 005_billing.sql
-- Tables:    subscriptions, invoices, payments
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- subscriptions
-- One-to-Many: users -> subscriptions (full history retained; exactly one
-- row may be 'active' or 'trialing' per user at a time -- enforced below via
-- a partial unique index, since a plain UNIQUE(user_id) would forbid the
-- historical rows we want to keep for churn/upgrade analytics).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS subscriptions (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_code               VARCHAR(50) NOT NULL,       -- 'free' | 'pro' | 'enterprise'
    status                  subscription_status_t NOT NULL DEFAULT 'trialing',
    current_period_start    TIMESTAMPTZ NOT NULL,
    current_period_end      TIMESTAMPTZ NOT NULL,
    cancel_at_period_end    BOOLEAN NOT NULL DEFAULT FALSE,
    payment_provider_id     VARCHAR(255),                -- e.g. Stripe subscription id
    created_at              TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT ck_subscriptions_period_valid CHECK (current_period_end > current_period_start)
);

CREATE TRIGGER trg_subscriptions_updated_at
    BEFORE UPDATE ON subscriptions
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX IF NOT EXISTS ix_subscriptions_user_id ON subscriptions (user_id);
-- Business rule enforced in the schema, not just application code: at most
-- one active/trialing subscription per user.
CREATE UNIQUE INDEX IF NOT EXISTS uq_subscriptions_one_active_per_user
    ON subscriptions (user_id) WHERE status IN ('active', 'trialing');

-- ---------------------------------------------------------------------------
-- invoices
-- One-to-Many: subscriptions -> invoices
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS invoices (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subscription_id     UUID NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    invoice_number      VARCHAR(50) NOT NULL,
    amount_due          NUMERIC(12, 2) NOT NULL,
    amount_paid         NUMERIC(12, 2) NOT NULL DEFAULT 0,
    currency            CHAR(3) NOT NULL DEFAULT 'USD',
    status              invoice_status_t NOT NULL DEFAULT 'draft',
    due_date            DATE NOT NULL,
    issued_at           TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    paid_at             TIMESTAMPTZ,

    CONSTRAINT uq_invoices_invoice_number UNIQUE (invoice_number),
    CONSTRAINT ck_invoices_amounts_nonnegative CHECK (amount_due >= 0 AND amount_paid >= 0),
    CONSTRAINT ck_invoices_currency_format CHECK (currency ~ '^[A-Z]{3}$')
);

CREATE INDEX IF NOT EXISTS ix_invoices_subscription_id ON invoices (subscription_id);
CREATE INDEX IF NOT EXISTS ix_invoices_user_id ON invoices (user_id);
CREATE INDEX IF NOT EXISTS ix_invoices_status_due ON invoices (status, due_date) WHERE status = 'open';

-- ---------------------------------------------------------------------------
-- payments
-- One-to-Many: invoices -> payments (supports retried/partial payments);
-- also linked directly to users for fast "all payments by this user" queries
-- without joining through invoices/subscriptions.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS payments (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                     UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    invoice_id                  UUID REFERENCES invoices(id) ON DELETE SET NULL,
    amount                      NUMERIC(12, 2) NOT NULL,
    currency                    CHAR(3) NOT NULL DEFAULT 'USD',
    status                      payment_status_t NOT NULL DEFAULT 'pending',
    payment_method              VARCHAR(50),             -- 'card' | 'paypal' | 'bank_transfer'
    provider_transaction_id     VARCHAR(255),
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_payments_provider_txn UNIQUE (provider_transaction_id),
    CONSTRAINT ck_payments_amount_positive CHECK (amount > 0)
);

CREATE INDEX IF NOT EXISTS ix_payments_user_id ON payments (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_payments_invoice_id ON payments (invoice_id);
CREATE INDEX IF NOT EXISTS ix_payments_status ON payments (status) WHERE status = 'pending';

COMMIT;
