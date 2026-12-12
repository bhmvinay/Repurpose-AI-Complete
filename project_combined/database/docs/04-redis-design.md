# 04 — Redis Cache & Real-Time Design

Redis serves four distinct roles in this architecture, kept in **separate
logical DBs (or separate clusters at scale)** so a traffic spike in one
never evicts another's working set.

| DB index | Role | Eviction policy |
|---|---|---|
| 0 | Application read-through cache | `allkeys-lru` |
| 1 | Celery broker (task queue) | `noeviction` (queue data is never disposable) |
| 2 | Celery result backend | `volatile-ttl` |
| 3 | Rate limiting counters | `volatile-ttl` |
| 4 | Session store | `volatile-ttl` |

## Key naming convention

`{domain}:{entity}:{id}:{sub-resource}` — colon-delimited, lowercase,
always includes the entity id right after its type so `SCAN`/`KEYS`
patterns and TTL audits stay predictable:

```
dashboard:stats:{user_id}
analytics:overview:{user_id}
content:list:{user_id}:{page}:{page_size}
ratelimit:auth:{ip_address}
ratelimit:api:{api_key_id}
session:{session_token_hash}
notif:unread_count:{user_id}
job:status:{generated_content_id}
lock:upload:{upload_id}
```

## Read-through cache (DB 0)

| Key pattern | TTL | Invalidated on |
|---|---|---|
| `dashboard:stats:{user_id}` | 30s | New upload, job completion (explicit `DEL` — see below) |
| `analytics:overview:{user_id}` | 60s | New completed generation |
| `analytics:usage:{user_id}:{range}` | 5 min | Time-based only (range queries are naturally a bit stale) |
| `content:list:{user_id}:{page}:{page_size}` | 15s | New upload/delete for that user |
| `templates:public:{category}` | 10 min | Template create/update/publish |

**Invalidation strategy: explicit `DEL` on write, TTL as the safety net.**
Every service method that mutates a cached entity's underlying data issues
a targeted `DEL` (or `DEL` on a small, known set of keys) immediately after
its DB commit — e.g. completing a generation job deletes
`dashboard:stats:{user_id}` and `analytics:overview:{user_id}` for that
user. The TTL exists purely as a backstop against a missed invalidation
path, not as the primary mechanism — this keeps the UI from ever showing
minutes-stale data after an action the user just took, while still
protecting against invalidation bugs.

Pattern-based invalidation (`SCAN` + `DEL` for `content:list:{user_id}:*`)
is used only for the paginated list caches, where the exact key can't be
known at write time (page/page_size vary per client).

## Rate limiting (DB 3)

Sliding-window counters via `fastapi-limiter`-style `INCR` + `EXPIRE`:

```
ratelimit:auth:{ip}          -- 10 requests / 60s  (login, register, forgot-password)
ratelimit:api:{api_key_id}   -- plan-dependent: 60/min (free), 300/min (pro), 1000/min (enterprise)
ratelimit:upload:{user_id}   -- 20 uploads / hour (abuse guard, independent of API rate limit)
```

Each key: `INCR key; if reply == 1: EXPIRE key window_seconds`. Atomic via
a single Lua script (`EVAL`) in production to avoid a race between `INCR`
and `EXPIRE` under concurrent requests.

## Session store (DB 4)

```
session:{session_token_hash} -> { user_id, ip_address, created_at }   TTL = session lifetime
```
Mirrors the Postgres `sessions` table (which retains full history for
security review) but is checked on **every** authenticated request from
Redis first — Postgres is the source of truth for session *revocation
audits*, Redis is the millisecond-latency path for "is this session still
valid" on the hot path. Revoking a session (logout, admin-forced) does
both: `UPDATE sessions SET revoked_at = now()` and `DEL session:{token_hash}`
in the same request.

## Real-time notifications (pub/sub)

```
PUBLISH notif:user:{user_id}  '{"type":"job_completed","title":"...","id":"..."}'
```
The API's WebSocket/SSE endpoint (one connection per logged-in user)
subscribes to `notif:user:{user_id}`. The Celery task that completes a
generation job writes the `notifications` row to Postgres **and**
publishes to this channel in the same step — Postgres remains the durable
record (so a notification still shows up on next login even if no one was
subscribed), Redis pub/sub is purely the low-latency "push it to an open
tab right now" mechanism, not a store of record.

## Job status polling cache

```
job:status:{generated_content_id} -> { status, updated_at }   TTL = 5 min after completion
```
The frontend polls `/jobs/{id}` while a generation is in progress. Rather
than hitting Postgres on every poll (potentially every 1-2s per active
job, across many users), the Celery task writes this key on every status
transition; the API checks Redis first and only falls back to Postgres on
a cache miss (key expired, or job predates this cache layer).

## Distributed locks

```
lock:upload:{upload_id}   -- SET key value NX PX 30000
```
Guards against a double-submit (user double-clicks "generate") triggering
two identical Celery jobs for the same upload+content_type before the
first has updated status away from `pending`.

## Why not put the queue itself in Postgres

Celery's broker (DB 1) and result backend (DB 2) are Redis rather than
Postgres `LISTEN/NOTIFY` or a `SKIP LOCKED` job table, specifically because
this system already needs Redis for caching/rate-limiting/sessions — reusing
it for the queue avoids running a second piece of infrastructure, and
Redis's list/stream primitives handle the "many workers competing for the
next job" pattern natively without hand-rolled row locking.
