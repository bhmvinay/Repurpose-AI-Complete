# 06 — Scalable Design & Best Practices

## Connection management

Application processes never connect directly to Postgres at scale — every
connection goes through **PgBouncer** in `transaction` pooling mode:
- Postgres connections are expensive (each is a full OS process); a fleet
  of API pods/Celery workers opening one connection per request would
  exhaust `max_connections` long before the database itself is the
  bottleneck.
- `transaction` mode (not `session`) is required specifically because this
  schema uses `SET LOCAL app.current_user_id` per-transaction for the
  audit trigger (see `sql/008_audit_triggers.sql`) — `SET LOCAL` is
  transaction-scoped, which is exactly what `transaction` pooling
  preserves correctly (session-level `SET` would leak across pooled
  connections and is deliberately avoided).
- Target: PgBouncer pool size ≈ `(core_count * 2) + effective_spindle_count`
  on the Postgres side (standard sizing heuristic), with application-side
  pool sizes tuned down accordingly — the app should never hold more
  connections open than PgBouncer can usefully multiplex.

## Read replicas

- One or more async streaming replicas, with the application's read layer
  routing **analytics, dashboard, and history queries** (read-heavy,
  tolerate a few seconds of replication lag) to a replica, while all
  writes and anything read-immediately-after-write (e.g. "show the upload
  I just created") go to the primary.
- This read/write split is implemented at the repository layer (see the
  paired backend design) via two connection pools, not by the application
  guessing per-query — a repository method is explicitly bound to
  "primary" or "replica" based on its consistency requirement.

## Partitioning

**`analytics`** is range-partitioned by `event_date` (see
`sql/006_engagement.sql`) from day one — this table's write volume grows
with total platform usage, unbounded, and nearly every query already
filters by a date range, so partition pruning is a near-free win from the
first migration rather than a painful retrofit later.

**`activity_logs`** and **`audit_logs`** are the next candidates once
volume warrants it (guideline: partition once a table exceeds ~50M rows
or its primary index no longer fits comfortably in shared_buffers).
Recommended approach when that threshold is hit:
```sql
-- Convert to partitioned table via a rename + partitioned recreate,
-- backfilled from the old table, then atomically swapped in a single
-- transaction (see PostgreSQL docs on "Migrating from a Non-Partitioned Table").
```
Automate partition creation/rotation with `pg_partman` rather than the
manual monthly `CREATE TABLE ... PARTITION OF` statements used for the
first few months in `006_engagement.sql` — those exist to make the initial
migration self-contained and reviewable, not as the long-term operational
process.

**Old partition lifecycle:** partitions older than the active
query/compliance window (e.g. 13 months for `analytics`) are detached
(`ALTER TABLE ... DETACH PARTITION`) and archived to object storage as
Parquet/CSV rather than dropped outright, keeping the live table lean
while preserving history for compliance/long-tail analytics via an
external query engine (Athena/BigQuery-style) instead of the OLTP database.

## Horizontal scaling of the application tier

- API pods are stateless (sessions live in Redis/Postgres, not in-process)
  — scale horizontally behind a load balancer with no sticky-session
  requirement.
- Celery workers scale independently per queue: a `generation` queue
  (CPU/GPU-bound, scales with AI provider throughput) separate from an
  `email`/`maintenance` queue (lightweight, low concurrency needed) so a
  burst of video-generation jobs never starves password-reset emails.

## Caching layers (summary — full detail in `04-redis-design.md`)

Three layers, each catching what the one before it misses:
1. **CDN** in front of static/media assets (`/media/*`, exported files) —
   never hits the application at all for a cache hit.
2. **Redis read-through cache** for computed/aggregated data (dashboards,
   analytics overviews) — catches repeat requests for the same expensive
   query.
3. **Postgres itself**, tuned with `shared_buffers`/`effective_cache_size`
   sized to keep the hot working set (recent partitions, active
   subscriptions, active sessions) in memory — the indexing strategy in
   `02-indexes-and-constraints.md` (partial indexes on "active" subsets)
   exists specifically to keep this hot set small.

## Search & CDC (change data capture)

Full-text search over `projects`/`templates` starts with Postgres
`pg_trgm`/`GIN` (already in `009_additional_indexes.sql`) — sufficient
until search relevance/volume outgrows it. When it does, add a CDC
pipeline (Debezium reading the Postgres WAL, or a Postgres logical
replication slot) streaming changes to Elasticsearch/OpenSearch rather
than dual-writing from the application — the application should only ever
write to Postgres; every derived store (search index, Mongo analytics
rollups, cache) is kept in sync by a downstream consumer of that single
source of truth.

## Multi-tenancy posture

This schema uses **shared tables with a `user_id`/`project_id` scoping
column** (pool model) rather than schema-per-tenant or database-per-tenant
— appropriate for a SaaS with a large number of small-to-medium tenants
(individual creators and small teams) rather than a handful of very large
enterprise tenants. Every query in the service layer must filter by the
authenticated user's scope (enforced today at the application layer via
the repository pattern; **Postgres Row-Level Security (RLS)** is the
recommended hardening step before handling regulated data at scale —
policies would mirror the existing `owner_id`/`user_id` columns almost
directly, e.g.:
```sql
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
CREATE POLICY project_owner_isolation ON projects
    USING (owner_id = current_setting('app.current_user_id')::UUID);
```
Not enabled by default in the shipped migrations because RLS policies
must be co-designed with the exact set of DB roles the application uses
(app role vs. admin/reporting role) — a decision left to the deploying
team rather than assumed here.

## Best practices checklist applied throughout this design

- ✅ Every table has `created_at`; every mutable table has `updated_at`
  maintained by trigger (never trusted to application code, which can
  forget).
- ✅ Every FK has an explicit, reviewed `ON DELETE` policy.
- ✅ No `SELECT *` assumed anywhere in the query patterns this index set
  is designed for — covering indexes exist specifically to avoid it on
  hot paths.
- ✅ Money stored as `NUMERIC`, never `FLOAT`/`REAL` (exact decimal
  arithmetic for `invoices`/`payments`).
- ✅ Timestamps are `TIMESTAMPTZ` everywhere, never naive `TIMESTAMP` —
  no ambiguity across a multi-region deployment.
- ✅ Enums used for small, stable value sets (`content_type_t`,
  `subscription_status_t`); `VARCHAR` + application-level validation used
  instead where the value set is expected to grow without a migration
  (`plan_code`, `payment_method`).
- ✅ Secrets (`api_keys`, `sessions`, `tokens`) store only hashes, never
  raw values — see `sql/007_security_and_audit.sql` header comment.
- ✅ Compliance-sensitive tables (`audit_logs`) are structurally
  append-only (documented `REVOKE UPDATE, DELETE` step for the app's DB
  role).
- ✅ Every migration is idempotent (`IF NOT EXISTS`, `ON CONFLICT DO
  NOTHING`) and independently transactional — safe to re-run, safe to
  apply one at a time in CI/CD.
