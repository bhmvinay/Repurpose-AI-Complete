# 02 — Indexing Strategy & Constraints

## Index philosophy

Every index in the `sql/` migrations is tied to a specific, named query
pattern in a comment — no speculative "index everything" and no missing
index on a foreign key that's actually queried. Four index types are used
deliberately:

| Type | Used for | Example |
|---|---|---|
| B-tree (default) | Equality/range lookups, sort keys | `ix_generated_content_user_created (user_id, created_at DESC)` |
| Partial | Index only the "hot" subset of a table | `ix_uploads_status ... WHERE status IN ('processing','uploaded')` |
| GIN | JSONB containment, array containment, trigram search | `ix_projects_settings_gin`, `ix_hashtags_tags_gin` |
| Covering (`INCLUDE`) | Avoid a heap fetch for a known hot list query | `ix_generated_content_dashboard` |

### Why partial indexes matter here

Tables like `uploads`, `generated_content`, `tokens`, and `subscriptions`
have a small "active" working set and a large "settled" history (completed
jobs, used tokens, expired subscriptions). A partial index
(`WHERE status IN (...)`) keeps the index that the hot path
(job pollers, dashboards) actually hits small enough to stay in memory
indefinitely, instead of growing linearly with all-time history.

### Composite index column order

Every composite index is ordered **equality columns first, range/sort
column last** — e.g. `(user_id, created_at DESC)`, never
`(created_at, user_id)` — so a single index serves both "this user's rows"
(equality) and "...most recent first" (range/sort) without a separate sort
step.

## Foreign key & constraint conventions

- **Every FK has an explicit `ON DELETE` policy.** Never left at the
  Postgres default (`NO ACTION`) — see `01-schema-design.md` for the
  cascade/restrict/soft-delete decision per table.
- **`CHECK` constraints enforce business invariants at the data layer**,
  not just in application code, because application code changes far more
  often than the database and a single bad migration/script/bulk-load
  should not be able to insert nonsense:
  - `ck_users_password_or_oauth` — a local account without a password hash
    is a corrupted signup, not a valid state.
  - `ck_invoices_amounts_nonnegative`, `ck_payments_amount_positive` —
    financial data cannot silently go negative.
  - `ck_feedback_rating_range` — a 1–5 rating column enforced at the schema
    level, so a UI bug can't write a rating of 47.
  - `ck_videos_duration_positive` / `ck_images_dimensions_positive` — media
    metadata that must be physically valid.
- **`UNIQUE` constraints, not just unique indexes, express identity**:
  `users.email`, `api_keys.key_hash`, `payments.provider_transaction_id`,
  `invoices.invoice_number` — anywhere a duplicate is a data-integrity bug,
  not just a slow query.
- **Partial unique indexes encode "at most one active X" rules** that a
  plain `UNIQUE` can't express because history must be retained:
  `uq_subscriptions_one_active_per_user` allows unlimited *historical*
  subscription rows per user but guarantees at most one
  `active`/`trialing` row at any time — a business rule enforced by
  Postgres itself, not just application code that could race under
  concurrent requests.

## Constraint-vs-application-logic boundary

The schema enforces what must **always** be true regardless of which
service or script touches the data (referential integrity, non-negative
money, valid ratings, one-active-subscription). It deliberately does
**not** try to enforce things that are legitimately business-logic and
change over time (e.g. "free plan users can have at most 3 projects" —
a quota, not a data-integrity invariant, and belongs in the service layer
where it can change without a migration).

## UUID primary keys

See `01-schema-design.md` → "UUID primary keys — rationale" for the full
discussion (no-coordination inserts, non-enumerable resource IDs,
merge-safety, and the partitioning mitigation for index fragmentation).

## Sample query plans this indexing strategy is built for

```sql
-- Dashboard: user's 20 most recent completed generations (index-only-ish
-- via the covering index in 009_additional_indexes.sql)
SELECT id, content_type, upload_id, created_at
FROM generated_content
WHERE user_id = $1 AND status = 'completed'
ORDER BY created_at DESC
LIMIT 20;

-- Analytics: daily generation volume by type for a project, last 30 days
-- (hits ix_analytics_project_date, partition pruning on event_date)
SELECT event_date, metric_name, SUM(metric_value)
FROM analytics
WHERE project_id = $1 AND event_date >= CURRENT_DATE - 30
GROUP BY event_date, metric_name;

-- Template gallery search (trigram GIN index, ILIKE-friendly)
SELECT id, name, category, uses_count
FROM templates
WHERE is_public = TRUE AND (name || ' ' || COALESCE(description,'')) ILIKE '%podcast%'
ORDER BY uses_count DESC
LIMIT 20;
```
