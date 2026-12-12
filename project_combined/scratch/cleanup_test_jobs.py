import sqlite3

def clean():
    con = sqlite3.connect("backend/repurpose_ai.db")
    cur = con.cursor()
    print("Distinct job types:", cur.execute("SELECT DISTINCT job_type FROM generation_jobs").fetchall())
    print("Sample rows:", cur.execute("SELECT id, job_type, created_at FROM generation_jobs LIMIT 5").fetchall())
    cur.execute("DELETE FROM generation_jobs WHERE job_type LIKE '%image%'")
    con.commit()
    count = cur.execute("SELECT count(*) FROM generation_jobs").fetchone()[0]
    print(f"Cleaned image jobs. Remaining total jobs: {count}")
    con.close()

if __name__ == "__main__":
    clean()
