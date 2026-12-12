// =============================================================================
// create_indexes.js
// Usage: mongosh "<connection_string>" create_indexes.js
// =============================================================================

const db = db.getSiblingDB("repurpose_ai");

// ai_generation_payloads: every read is by the Postgres job id.
db.ai_generation_payloads.createIndex({ generated_content_id: 1 }, { unique: true, name: "uq_generation_content_id" });
db.ai_generation_payloads.createIndex({ provider: 1, created_at: -1 }, { name: "ix_provider_created" });

// analytics_events: per-user timelines + TTL auto-expiry (90 days) of the raw firehose.
db.analytics_events.createIndex({ user_id: 1, occurred_at: -1 }, { name: "ix_user_occurred" });
db.analytics_events.createIndex({ project_id: 1, occurred_at: -1 }, { name: "ix_project_occurred", sparse: true });
db.analytics_events.createIndex({ event_name: 1, occurred_at: -1 }, { name: "ix_event_name_occurred" });
db.analytics_events.createIndex({ ingested_at: 1 }, { name: "ttl_ingested_at", expireAfterSeconds: 60 * 60 * 24 * 90 });

// activity_event_details: lookup by Postgres activity_logs.id + TTL (180 days).
db.activity_event_details.createIndex({ activity_log_id: 1 }, { unique: true, name: "uq_activity_log_id" });
db.activity_event_details.createIndex({ created_at: 1 }, { name: "ttl_created_at", expireAfterSeconds: 60 * 60 * 24 * 180 });

// content_bodies: 1:1 with generated_content, plus a text index for future
// full-text search over generated drafts.
db.content_bodies.createIndex({ generated_content_id: 1 }, { unique: true, name: "uq_generation_content_id" });
db.content_bodies.createIndex({ body_markdown: "text" }, { name: "ix_body_fulltext" });

print("All indexes created.");
