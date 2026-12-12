import sqlite3

conn = sqlite3.connect('backend/repurpose_ai.db')
cur = conn.cursor()

print("Tables:")
for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    print(" -", r[0])

print("\nUsers:")
for u in cur.execute("SELECT id, name, email FROM users").fetchall():
    print(" -", u)

print("\nContent Items:")
for c in cur.execute("SELECT count(*), content_type, status FROM content_items GROUP BY content_type, status").fetchall():
    print(" -", c)

print("\nGeneration Jobs:")
for j in cur.execute("SELECT count(*), job_type, status FROM generation_jobs GROUP BY job_type, status").fetchall():
    print(" -", j)

print("\nExport Records:")
for e in cur.execute("SELECT count(*) FROM export_records").fetchall():
    print(" - Total exports:", e[0])

print("\nActivity Logs:")
for a in cur.execute("SELECT count(*) FROM activity_logs").fetchall():
    print(" - Total activity logs:", a[0])
