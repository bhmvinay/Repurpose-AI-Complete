Redis has no schema-migration files to run (it's a cache/queue, not a
system of record) -- see `../docs/04-redis-design.md` for the full key
design, TTLs, rate-limiting scheme, pub/sub channels, and DB-per-concern
layout.
