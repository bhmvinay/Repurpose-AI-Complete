// =============================================================================
// create_collections.js
// Usage: mongosh "<connection_string>" create_collections.js
// Creates all four collections with schema validation attached.
// =============================================================================

const db = db.getSiblingDB("repurpose_ai");

function createValidated(name, schemaFile) {
  const schema = JSON.parse(cat(schemaFile));
  db.createCollection(name, {
    validator: schema,
    validationLevel: "strict",
    validationAction: "error",
  });
  print(`Created collection: ${name}`);
}

createValidated("ai_generation_payloads", "ai_generation_payloads.schema.json");
createValidated("analytics_events", "analytics_events.schema.json");
createValidated("activity_event_details", "activity_event_details.schema.json");
createValidated("content_bodies", "content_bodies.schema.json");

print("All collections created with validation.");
