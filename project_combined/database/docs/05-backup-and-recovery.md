# 05 — Backup Strategy & Disaster Recovery

## Targets

| Store | RPO (max data loss) | RTO (max downtime) |
|---|---|---|
| PostgreSQL (primary) | 5 minutes | 30 minutes |
| MongoDB | 1 hour | 1 hour |
| Redis | Best-effort (cache/queue — see below) | Minutes (rebuild from source) |

## PostgreSQL

**Continuous protection: WAL archiving + PITR.**
- `archive_mode = on`, WAL segments shipped continuously to object storage
  (S3-compatible) via `archive_command` (or a managed tool like `pgBackRest`
  / `WAL-G` — recommended over hand-rolled `archive_command` scripts for
  their built-in compression, parallelism, and restore verification).
- This gives Point-In-Time Recovery to **any second**, not just to the last
  full backup — the actual mechanism behind the 5-minute RPO target
  (bounded by WAL shipping lag, not backup frequency).

**Base backups:**
- Full physical base backup (`pgBackRest full` or `pg_basebackup`) nightly.
- Incremental/differential backups every 6 hours between fulls (via
  `pgBackRest` incremental support) to shorten restore time without
  re-shipping a full multi-GB base backup each time.
- Backups stored in object storage with **cross-region replication**
  enabled on the bucket — a regional outage must not take out both the
  primary and its backups.

**Retention:**
- Daily backups: 35 days.
- Weekly backups: 12 weeks.
- Monthly backups: 12 months (7 years for anything touching `invoices`/
  `payments`, per typical financial record-keeping requirements — confirm
  against your actual jurisdiction).

**Logical backups (secondary, not primary DR mechanism):**
- Nightly `pg_dump --format=custom` per-database, retained 14 days.
- Purpose: fast single-table/single-row restores ("restore just the
  `templates` table to yesterday") without a full PITR restore, and a
  format-independent export if ever migrating off the current Postgres
  major version.

**Read replica as a first line of defense:**
- At least one streaming replica (async is fine for DR; sync only if RPO=0
  is a hard requirement for a specific deployment). A replica is not a
  backup on its own (it replicates corruption/accidental deletes
  instantly) but it *is* the fastest recovery path for infrastructure
  failure (primary host dies → promote replica in under a minute) and
  offloads read-heavy analytics queries from the primary day-to-day (see
  `06-scalability-and-best-practices.md`).

**Restore runbook (tested quarterly, not just written once):**
1. Provision a fresh Postgres instance from the latest base backup.
2. Replay WAL up to the target timestamp (`recovery_target_time`).
3. Run `sql/run_all.sql` idempotency check (migrations should be no-ops on
   a restored DB already at the latest schema version — confirms schema
   and data are in sync).
4. Point a **staging** copy of the app at the restored instance, run the
   smoke-test suite, verify row counts on `users`/`payments`/`invoices`
   against pre-incident monitoring dashboards.
5. Only after (4) passes: cut the app's `DATABASE_URL` over.
6. Post-incident: diff `audit_logs` between the restore point and incident
   time to identify exactly what, if anything, needs manual reconciliation.

## MongoDB

- `mongodump` nightly (or continuous via a managed provider's point-in-time
  backup, e.g. Atlas continuous backups) — since Mongo here holds
  raw/derived data (payloads, event firehose, activity details) that is
  either reconstructible from Postgres+provider logs or has a
  90/180-day TTL already, a 1-hour RPO is an acceptable trade for lower
  operational overhead than running Mongo PITR oplog shipping.
- `content_bodies` (the one collection with no TTL and no easy
  reconstruction — it's the actual generated text) gets its own more
  frequent snapshot: every 15 minutes via oplog-tailing to object storage,
  independent of the nightly dump for the other three collections.
- Retention: 14 days of nightly dumps, 6 months of `content_bodies`
  point-in-time snapshots.

## Redis

Redis here holds three kinds of data with three different backup postures:
1. **Cache (DB 0)** — no backup. Fully reconstructible from Postgres/Mongo
   on a cache miss; backing it up would be wasted effort.
2. **Celery queue/results (DB 1-2)** — no backup, but `appendonly yes`
   (AOF) enabled so an in-flight queue survives a Redis *restart*
   (not a full data-loss event) without losing queued jobs mid-processing.
3. **Sessions (DB 4)** — RDB snapshot every 15 minutes. Worst case on total
   loss: every user is logged out and must re-authenticate — an
   inconvenience, not a data-integrity incident, so this is intentionally
   the lowest-effort backup tier.

## Cross-cutting practices

- **Backup verification is automated, not assumed**: a scheduled job
  restores the latest Postgres backup into an ephemeral instance weekly
  and runs `SELECT COUNT(*)` against every table, diffed against expected
  ranges — catches silent backup corruption long before an actual
  incident.
- **Secrets and encryption keys are backed up separately** from the data
  they protect (a different vault/KMS with its own access policy) — an
  attacker (or an accidental public bucket) who gets the data backup alone
  should not also get the means to decrypt it.
- **Backups are encrypted at rest** (SSE-KMS or equivalent) and in transit
  during the backup/restore transfer itself.
- **Access to production backups is separately audited** from access to
  production itself — an engineer with read access to the live DB does
  not automatically have access to download historical backups.
