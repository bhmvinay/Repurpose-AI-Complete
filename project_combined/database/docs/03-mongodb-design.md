# 03 — MongoDB Collection Design

## What goes in Mongo, and why

Postgres owns structure and integrity; Mongo owns **volume and volatility**.
Four collections hold data that would either bloat Postgres row size,
churn its schema constantly, or arrive at a write rate better suited to
Mongo's horizontal scaling model:

| Collection | Replaces/extends | Why not Postgres |
|---|---|---|
| `ai_generation_payloads` | Raw request/response for each `generated_content` job | Every AI provider (OpenAI, ElevenLabs, Runway...) returns a differently-shaped JSON blob; forcing one relational shape here means constant migrations. Kept out of `generated_content.result_json` entirely to keep that Postgres row small and fast to scan. |
| `analytics_events` | Raw, granular event stream (every click/view/impression) | Orders of magnitude higher write volume than the daily-rollup `analytics` table in Postgres, which is fed *from* this collection by a periodic aggregation job. |
| `activity_event_details` | Extended context for `activity_logs` rows | `activity_logs.metadata JSONB` holds a small summary; full request/response bodies, stack traces, and diffs for debugging live here, referenced by the Postgres row's `id`. |
| `content_bodies` | Large generated text (full blog drafts, transcripts) | Multi-KB/MB text blobs that are read as a whole document, never joined against, never filtered by internal fields — a poor fit for row storage, a good fit for document storage. |

**Rule of thumb applied throughout:** if a piece of data needs a `JOIN`,
a `FOREIGN KEY`, or a money/quota invariant — it's Postgres. If it's
schema-variable, write-heavy, and read back whole by a single key — it's
Mongo, referenced by the Postgres UUID.

## Collection schemas (JSON Schema validators)

See `mongo/*.schema.json` for the enforced `$jsonSchema` validators and
`mongo/create_collections.js` / `mongo/create_indexes.js` for the
executable setup. Summary:

### `ai_generation_payloads`
```json
{
  "_id": "ObjectId",
  "generated_content_id": "UUID (string, references Postgres generated_content.id)",
  "provider": "openai | elevenlabs | runway | mock",
  "request_payload": { "...provider-specific request body, unindexed" },
  "response_payload": { "...provider-specific response body, unindexed" },
  "raw_tokens": { "prompt": 120, "completion": 340 },
  "created_at": "ISODate"
}
```
Sharded (once multi-region) on `generated_content_id` (hashed) — every
lookup is by that single key.

### `analytics_events`
```json
{
  "_id": "ObjectId",
  "user_id": "UUID (string)",
  "project_id": "UUID (string, nullable)",
  "event_name": "string, e.g. 'content_viewed', 'export_clicked'",
  "properties": { "...free-form event properties" },
  "session_id": "string",
  "occurred_at": "ISODate",
  "ingested_at": "ISODate"
}
```
This is the **raw firehose**; a scheduled job (Celery beat, hourly) rolls
it up into the Postgres `analytics` table's daily `metric_name`/`metric_value`
rows, then this collection is aged out to cold storage after 90 days (see
backup doc).

### `activity_event_details`
```json
{
  "_id": "ObjectId",
  "activity_log_id": "UUID (string, references Postgres activity_logs.id)",
  "request": { "method": "POST", "path": "/api/v1/content/upload", "headers": {}, "body_excerpt": "..." },
  "response_status": 201,
  "stack_trace": "string, nullable — only present on error-path logs",
  "created_at": "ISODate"
}
```

### `content_bodies`
```json
{
  "_id": "ObjectId",
  "generated_content_id": "UUID (string, unique, references Postgres generated_content.id)",
  "content_type": "blog | transcript | long_form_social",
  "body_markdown": "string, the full generated text",
  "revision": 1,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

## Indexing strategy in Mongo

- `{ generated_content_id: 1 }` (unique where 1:1, e.g. `content_bodies`) —
  every read is "give me the body for this Postgres row."
- `{ user_id: 1, occurred_at: -1 }` on `analytics_events` — per-user event
  timelines, mirroring the Postgres composite-index-order convention
  (equality first, sort/range last).
- TTL index on `analytics_events.ingested_at` (90 days) and
  `activity_event_details.created_at` (180 days) — Mongo natively expires
  these documents; no manual cleanup job needed for the raw firehose once
  it's been rolled up into Postgres.

## Consistency model between Postgres and Mongo

- Postgres UUIDs are the **only** cross-store join key, stored as plain
  strings in Mongo (no attempt to use Mongo's ObjectId as a shared key).
- Writes are **Postgres-first**: the `generated_content` row is inserted/
  updated in Postgres inside the Celery task *before* the Mongo payload
  write, so a Mongo write failure never leaves an orphaned "completed" job
  with no queryable status. A Mongo write failure is logged and retried;
  it never blocks marking the Postgres job complete.
- No distributed transactions, no two-phase commit — this is an accepted
  eventual-consistency boundary. The **only** query that must combine both
  stores (e.g. "show me the full generation payload for debugging") is an
  admin/support tool, not a hot user-facing path, so brief inconsistency
  windows are an acceptable trade for not coupling the two databases
  transactionally.
