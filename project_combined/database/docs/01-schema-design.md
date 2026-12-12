# 01 — Schema Design, Normalization & Relationships

## Normalization approach

The schema is normalized to **3NF** as the default, with two deliberate,
documented exceptions where controlled denormalization buys real
performance:

**1NF** — every column holds a single atomic value. The two arrays in the
schema (`hashtags.tags TEXT[]`, `api_keys.scopes TEXT[]`) are the accepted
exception: they are *label sets* with no independent identity, queried only
as "contains" (`@>`, GIN-indexed), and would otherwise require a pointless
`hashtag_tags(id, hashtag_id, tag)` join table that adds a join for zero
query-pattern benefit. Genuinely relational data (roles, permissions,
collaborators) is **never** flattened into arrays.

**2NF** — every non-key column depends on the *whole* primary key, not part
of it. This is why join tables with a composite PK carry no non-key data
beyond their own metadata (`user_roles.assigned_at` depends on the
*pair* `(user_id, role_id)`, not on either alone — valid 2NF).

**3NF** — no non-key column depends on another non-key column
(no transitive dependency). Example of what we avoided: storing
`users.plan_name` directly on the user row would make `plan_name` depend on
`subscriptions.plan_code`, not on `users.id` — instead, current plan is
*derived* by querying `subscriptions` for the active row.

**Deliberate denormalization (documented, not accidental):**
1. `generated_content` duplicates `user_id` even though it's derivable via
   `uploads.user_id` → `uploads.project_id` → `projects.owner_id`. Every
   dashboard/history/analytics query filters by "content belonging to this
   user" — forcing a 2-hop join for the single most common query pattern
   in the app would be normalization for its own sake. `user_id` here is
   an indexed, denormalized read-path shortcut, not a second source of
   truth (it's set once at insert and never updated).
2. `templates.uses_count` is a denormalized counter (incremented by the
   application/trigger on each use) instead of `COUNT(*)` over
   `generated_content.template_id` on every page load of the template
   gallery.

## Supertype/subtype pattern: `generated_content` + 6 subtypes

`captions`, `summaries`, `hashtags`, `videos`, `images`, and `audio` do not
each duplicate `upload_id`, `user_id`, `status`, `ai_provider`,
`tokens_used`, etc. Instead:

- `generated_content` is the **supertype**: one row per AI generation job,
  regardless of output type, with every field common to all six.
- Each subtype table holds **only** its type-specific columns and a
  `UNIQUE NOT NULL` foreign key back to `generated_content.id`.

This is the standard relational technique for "one of several possible
subtypes" and gives three concrete wins over either (a) one giant table
with 20+ nullable columns or (b) six fully independent tables:
- `content_type_t` + a single `generated_content` table means
  `/history`, `/dashboard`, and `/analytics` never need a `UNION ALL`
  across six tables to answer "show me this user's last 20 outputs."
- Each subtype table stays narrow and fully `NOT NULL` internally (a
  `videos` row is never missing `duration_seconds` because it's a caption).
- Adding a 7th content type (e.g. `blog_posts`) is one new table + one new
  enum value — zero changes to any existing table.

## Relationship inventory

### One-to-One
| Relationship | Enforced via |
|---|---|
| `generated_content` ↔ `captions` / `summaries` / `hashtags` / `videos` / `images` / `audio` | `UNIQUE` constraint on the subtype's FK column (not just an index — `UNIQUE` is what makes it 1:1 instead of 1:M) |

### One-to-Many
| Parent | Child | Notes |
|---|---|---|
| `users` | `projects` | via `owner_id` |
| `users` | `uploads`, `generated_content`, `notifications`, `api_keys`, `sessions`, `tokens`, `feedback`, `activity_logs`, `audit_logs`, `payments`, `subscriptions` | standard ownership FK |
| `projects` | `uploads` | |
| `uploads` | `generated_content` | one upload → many generated outputs |
| `templates` | `generated_content` | nullable FK — a job need not use a template |
| `subscriptions` | `invoices` | full billing history retained |
| `invoices` | `payments` | supports retried/partial payments — nullable FK so a payment can also exist ad hoc |
| `generated_content` | `feedback`, `analytics` | |

### Many-to-Many
| Entities | Join table | Extra attributes on the join |
|---|---|---|
| `users` ↔ `roles` | `user_roles` | `assigned_at`, `assigned_by` |
| `roles` ↔ `permissions` | `role_permissions` | none — pure association |
| `projects` ↔ `users` | `project_collaborators` | `role` (viewer/editor/admin), `invited_at`, `accepted_at` |

All three join tables use a **composite primary key** (`PRIMARY KEY (a_id, b_id)`)
rather than a surrogate UUID `id`, since the pair itself is the natural key
and no other table ever needs to reference a "membership" row by its own
identity.

## Why RBAC is modeled as `roles` + `permissions` + two join tables

Rather than a single `users.role VARCHAR` column:
- A user can hold **multiple roles** simultaneously (e.g. `manager` on one
  team, `admin` platform-wide) — only representable via a join table.
- Permissions are **composable** and independently auditable
  (`resource + action`, e.g. `billing.manage`) — new permissions are new
  rows, never schema/code changes, and `role_permissions` gives a single
  place to answer "who can delete a project" for a security review.
- `roles.is_system_role` protects the three seeded roles from accidental
  deletion via the admin API while still allowing custom roles later.

## Soft delete vs. hard delete

`deleted_at TIMESTAMPTZ` (soft delete) is used on `users`, `projects`, and
`uploads` — rows with financial, legal, or referential-integrity weight
that other tables (`payments`, `activity_logs`, `audit_logs`) must still be
able to reference after "deletion." Every other table either cascades
(`ON DELETE CASCADE` — safe to hard-delete, e.g. `notifications`,
`sessions`) or restricts (`ON DELETE RESTRICT` — must resolve dependent
rows first, e.g. deleting a `user` who has `invoices` on file). See each
migration file's `REFERENCES ... ON DELETE ...` clause for the exact
behavior per FK — it is never left at the default (`NO ACTION`) so the
behavior is always an explicit design decision, not a footgun.

## UUID primary keys — rationale

Every table uses `UUID PRIMARY KEY DEFAULT gen_random_uuid()` (via
`pgcrypto`) instead of `BIGSERIAL`:
- **No coordination needed across services** — the API layer, Celery
  workers, and (eventually) other microservices can all mint valid,
  globally-unique primary keys client-side before an INSERT, with zero
  round-trip to get a sequence value.
- **No enumeration/guessing** of other users' resource IDs via sequential
  integers (`/uploads/1042` → `/uploads/1043`) — a real security property
  for a multi-tenant SaaS with per-resource authorization.
- **Merge-safe** across environments/backups/read-replica promotions,
  where colliding auto-increment ranges are a recurring operational
  headache.
- Trade-off acknowledged: UUIDs are 16 bytes vs. 8 for `BIGINT`, and
  random (v4) UUIDs fragment B-tree index locality under very high insert
  rates. Mitigation: high-write-volume tables (`analytics`,
  `activity_logs`) are range-partitioned by date (see
  `06-scalability-and-best-practices.md`), which contains the
  fragmentation to each partition's own (small, recent) index rather than
  one ever-growing index.
