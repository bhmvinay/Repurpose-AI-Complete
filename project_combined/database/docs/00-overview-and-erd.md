# 00 — Overview & ER Diagram

## What this covers

A normalized PostgreSQL schema for the 26 requested tables, backing a
multi-tenant AI Content Repurposing SaaS, plus a complementary MongoDB layer
for high-volume/unstructured data and a Redis caching layer. See the sibling
documents in this folder for the deep dive on each concern:

| File | Covers |
|---|---|
| `01-schema-design.md` | Table-by-table design rationale, normalization (1NF-3NF), relationship types |
| `02-indexes-and-constraints.md` | Index strategy, constraint philosophy, UUID PK rationale |
| `03-mongodb-design.md` | Which data lives in Mongo instead of Postgres, and why, with collection schemas |
| `04-redis-design.md` | Cache key design, TTLs, rate limiting, pub/sub, session store |
| `05-backup-and-recovery.md` | Backup strategy, RPO/RTO targets, restore runbook |
| `06-scalability-and-best-practices.md` | Partitioning, read replicas, connection pooling, scaling playbook |

The `sql/` folder contains the actual migration scripts (numbered,
transactional, idempotent); `mongo/` contains JSON-schema validators and
index scripts for the Mongo collections; `diagrams/er-diagram.mmd` is the
Mermaid source for the diagram below.

## Why PostgreSQL *and* MongoDB

This is a deliberate polyglot-persistence split, not duplication:

- **PostgreSQL** is the system of record for anything with strong
  relationships, referential integrity requirements, or financial/legal
  weight: users, roles/permissions, projects, billing, and the structured
  *metadata* of every generated asset (status, timestamps, foreign keys).
- **MongoDB** holds high-volume, schema-flexible, mostly-append-only data
  where joins are rare and horizontal scale matters more than relational
  integrity: raw AI provider payloads, granular analytics events, activity
  log bodies, and large generated text blobs (full blog drafts, transcripts).

Every Mongo document that needs to be "the same thing" as a Postgres row
carries the Postgres `UUID` as a foreign reference field (e.g.
`generated_content_id`), never the other way around — Postgres never
queries into Mongo synchronously on the request path.

## Full ER Diagram

```mermaid
%% Repurpose AI SaaS -- Full Entity Relationship Diagram
%% Render with: https://mermaid.live, mermaid-cli, or any Markdown viewer with Mermaid support.

erDiagram
    USERS ||--o{ USER_ROLES : "assigned"
    ROLES ||--o{ USER_ROLES : "granted to"
    ROLES ||--o{ ROLE_PERMISSIONS : "has"
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : "granted via"

    USERS ||--o{ PROJECTS : "owns"
    USERS ||--o{ PROJECT_COLLABORATORS : "collaborates"
    PROJECTS ||--o{ PROJECT_COLLABORATORS : "shared with"

    PROJECTS ||--o{ UPLOADS : "contains"
    USERS ||--o{ UPLOADS : "uploaded by"

    UPLOADS ||--o{ GENERATED_CONTENT : "produces"
    TEMPLATES ||--o{ GENERATED_CONTENT : "used by"
    USERS ||--o{ GENERATED_CONTENT : "requested by"

    GENERATED_CONTENT ||--o| CAPTIONS : "specializes"
    GENERATED_CONTENT ||--o| SUMMARIES : "specializes"
    GENERATED_CONTENT ||--o| HASHTAGS : "specializes"
    GENERATED_CONTENT ||--o| VIDEOS : "specializes"
    GENERATED_CONTENT ||--o| IMAGES : "specializes"
    GENERATED_CONTENT ||--o| AUDIO : "specializes"

    USERS ||--o{ TEMPLATES : "authors (optional)"

    USERS ||--o{ SUBSCRIPTIONS : "subscribes"
    SUBSCRIPTIONS ||--o{ INVOICES : "billed via"
    INVOICES ||--o{ PAYMENTS : "settled by"
    USERS ||--o{ PAYMENTS : "makes"

    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ API_KEYS : "generates"
    USERS ||--o{ SESSIONS : "authenticates"
    USERS ||--o{ TOKENS : "issued"
    USERS ||--o{ FEEDBACK : "submits"
    USERS ||--o{ ACTIVITY_LOGS : "performs"
    USERS ||--o{ AUDIT_LOGS : "audited"
    USERS ||--o{ ANALYTICS : "tracked"

    PROJECTS ||--o{ ANALYTICS : "measured"
    GENERATED_CONTENT ||--o{ ANALYTICS : "measured"
    GENERATED_CONTENT ||--o{ FEEDBACK : "rated"

    USERS {
        uuid id PK
        varchar email UK
        varchar password_hash
        varchar full_name
        varchar avatar_url
        varchar auth_provider
        boolean is_active
        boolean is_verified
        timestamptz last_login_at
        timestamptz created_at
        timestamptz updated_at
        timestamptz deleted_at
    }

    ROLES {
        uuid id PK
        varchar name UK
        varchar description
        boolean is_system_role
        timestamptz created_at
    }

    PERMISSIONS {
        uuid id PK
        varchar code UK
        varchar description
        varchar resource
        varchar action
    }

    USER_ROLES {
        uuid user_id FK
        uuid role_id FK
        timestamptz assigned_at
    }

    ROLE_PERMISSIONS {
        uuid role_id FK
        uuid permission_id FK
    }

    PROJECTS {
        uuid id PK
        uuid owner_id FK
        varchar name
        varchar slug UK
        varchar status
        jsonb settings
        timestamptz created_at
        timestamptz updated_at
        timestamptz deleted_at
    }

    PROJECT_COLLABORATORS {
        uuid project_id FK
        uuid user_id FK
        varchar role
        timestamptz invited_at
        timestamptz accepted_at
    }

    UPLOADS {
        uuid id PK
        uuid project_id FK
        uuid user_id FK
        varchar original_filename
        varchar storage_path
        varchar mime_type
        bigint file_size_bytes
        numeric duration_seconds
        varchar status
        jsonb metadata
        timestamptz created_at
        timestamptz updated_at
        timestamptz deleted_at
    }

    GENERATED_CONTENT {
        uuid id PK
        uuid upload_id FK
        uuid user_id FK
        uuid template_id FK
        varchar content_type
        varchar status
        varchar ai_provider
        varchar ai_model
        int tokens_used
        int processing_ms
        text error_message
        timestamptz created_at
        timestamptz updated_at
    }

    CAPTIONS {
        uuid id PK
        uuid generated_content_id FK "UNIQUE"
        varchar platform
        text caption_text
        varchar tone
    }

    SUMMARIES {
        uuid id PK
        uuid generated_content_id FK "UNIQUE"
        text summary_text
        varchar style
        int word_count
    }

    HASHTAGS {
        uuid id PK
        uuid generated_content_id FK "UNIQUE"
        varchar platform
        text[] tags
    }

    VIDEOS {
        uuid id PK
        uuid generated_content_id FK "UNIQUE"
        varchar storage_path
        varchar aspect_ratio
        numeric duration_seconds
        varchar resolution
        varchar thumbnail_path
    }

    IMAGES {
        uuid id PK
        uuid generated_content_id FK "UNIQUE"
        varchar storage_path
        int width_px
        int height_px
        varchar format
    }

    AUDIO {
        uuid id PK
        uuid generated_content_id FK "UNIQUE"
        varchar storage_path
        numeric duration_seconds
        varchar voice
        varchar format
    }

    TEMPLATES {
        uuid id PK
        uuid created_by FK
        varchar name
        varchar category
        text prompt_template
        boolean is_public
        int uses_count
        timestamptz created_at
    }

    ANALYTICS {
        uuid id PK
        uuid user_id FK
        uuid project_id FK
        uuid generated_content_id FK
        varchar metric_name
        numeric metric_value
        jsonb dimensions
        date event_date
        timestamptz created_at
    }

    SUBSCRIPTIONS {
        uuid id PK
        uuid user_id FK
        varchar plan_code
        varchar status
        timestamptz current_period_start
        timestamptz current_period_end
        boolean cancel_at_period_end
        varchar payment_provider_id
        timestamptz created_at
        timestamptz updated_at
    }

    PAYMENTS {
        uuid id PK
        uuid user_id FK
        uuid invoice_id FK
        numeric amount
        varchar currency
        varchar status
        varchar payment_method
        varchar provider_transaction_id UK
        timestamptz created_at
    }

    INVOICES {
        uuid id PK
        uuid subscription_id FK
        uuid user_id FK
        varchar invoice_number UK
        numeric amount_due
        numeric amount_paid
        varchar currency
        varchar status
        date due_date
        timestamptz issued_at
        timestamptz paid_at
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        varchar type
        varchar title
        text message
        boolean is_read
        jsonb payload
        timestamptz created_at
    }

    API_KEYS {
        uuid id PK
        uuid user_id FK
        varchar name
        varchar key_prefix
        varchar key_hash UK
        text[] scopes
        timestamptz last_used_at
        timestamptz expires_at
        boolean revoked
        timestamptz created_at
    }

    ACTIVITY_LOGS {
        uuid id PK
        uuid user_id FK
        varchar action
        varchar resource_type
        uuid resource_id
        inet ip_address
        varchar user_agent
        jsonb metadata
        timestamptz created_at
    }

    SESSIONS {
        uuid id PK
        uuid user_id FK
        varchar session_token UK
        inet ip_address
        varchar user_agent
        timestamptz expires_at
        timestamptz created_at
        timestamptz revoked_at
    }

    TOKENS {
        uuid id PK
        uuid user_id FK
        varchar token_type
        varchar token_hash UK
        timestamptz expires_at
        boolean used
        timestamptz created_at
    }

    FEEDBACK {
        uuid id PK
        uuid user_id FK
        uuid generated_content_id FK
        int rating
        text comment
        varchar category
        timestamptz created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid actor_user_id FK
        varchar table_name
        uuid record_id
        varchar operation
        jsonb old_values
        jsonb new_values
        timestamptz created_at
    }

```

## Table inventory (26 tables, as requested)

| # | Table | Category |
|---|---|---|
| 1 | users | Identity |
| 2 | roles | Identity/RBAC |
| 3 | permissions | Identity/RBAC |
| 4 | projects | Workspace |
| 5 | uploads | Content ingestion |
| 6 | generated_content | Content (supertype) |
| 7 | captions | Content (subtype) |
| 8 | summaries | Content (subtype) |
| 9 | hashtags | Content (subtype) |
| 10 | videos | Content (subtype) |
| 11 | images | Content (subtype) |
| 12 | audio | Content (subtype) |
| 13 | templates | Content configuration |
| 14 | analytics | Metrics (partitioned) |
| 15 | subscriptions | Billing |
| 16 | payments | Billing |
| 17 | invoices | Billing |
| 18 | notifications | Engagement |
| 19 | api_keys | Security |
| 20 | activity_logs | Security/audit |
| 21 | sessions | Security |
| 22 | tokens | Security |
| 23 | feedback | Engagement |
| 24 | audit_logs | Compliance |

Plus 3 pure join tables implementing the Many-to-Many relationships:
`user_roles`, `role_permissions`, `project_collaborators`.
