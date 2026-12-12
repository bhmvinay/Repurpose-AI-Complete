import os
import sqlite3

for path in ["repurpose_ai.db", "../repurpose_ai.db", "database/repurpose_ai.db", "../database/repurpose_ai.db"]:
    if os.path.exists(path):
        print(f"=== DB at {path} ===")
        conn = sqlite3.connect(path)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        print("Tables:", tables)
        for t in ["generation_jobs", "content_items", "users"]:
            if t in tables:
                cnt = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                print(f"  {t}: {cnt} rows")
                if t == "generation_jobs" and cnt > 0:
                    rows = conn.execute(f"SELECT id, job_type, status, input_params, result_url, error_message FROM {t} WHERE status='COMPLETED' ORDER BY rowid DESC LIMIT 10").fetchall()
                    for r in rows:
                        print("    Completed Job:", r)
