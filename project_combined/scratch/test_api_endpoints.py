import asyncio
import os
import sys

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath("backend"))

import httpx
from app.main import app

async def run_video_api_tests():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("=" * 60)
        print("1. TEST /api/v1/generation/quota")
        print("=" * 60)
        q_res = await client.get("/api/v1/generation/quota")
        print(f"Quota Status: {q_res.status_code}")
        assert q_res.status_code == 200
        q_data = q_res.json()["data"]
        print("Quota payload:", q_data)
        assert "replicate_configured" in q_data
        assert "active_video_mode" in q_data

        print("\n" + "=" * 60)
        print("2. TEST /api/v1/video/generate WITH text_to_video MODE (NO REPLICATE TOKEN)")
        print("=" * 60)
        payload = {
            "prompt": "A red sports car speeding on a coastal highway",
            "duration_seconds": 6,
            "aspect_ratio": "16:9",
            "generation_mode": "text_to_video"
        }
        res = await client.post("/api/v1/video/generate", json=payload)
        print(f"Response Status: {res.status_code}")
        data = res.json()["data"]
        job_id = data["id"]
        print(f"Job ID: {job_id}, Initial Status: {data['status']}")



        job_data = {}
        for _ in range(10):
            await asyncio.sleep(0.5)
            job_res = await client.get(f"/api/v1/jobs/{job_id}")
            job_data = job_res.json()["data"]
            if job_data["status"] in ("completed", "failed"):
                break

        print(f"Job Final Status: {job_data['status']}")
        print(f"Job Error Message: {job_data.get('error_message')}")
        # When REPLICATE_API_TOKEN is not configured, text_to_video job MUST fail cleanly
        # and NOT silently fall back or produce a fake video!
        assert job_data["status"] == "failed"
        assert "REPLICATE_API_TOKEN" in str(job_data.get("error_message"))
        print("SUCCESS: text_to_video correctly reported failure without token!")

        print("\n" + "=" * 60)
        print("3. TEST /api/v1/generation/history")
        print("=" * 60)
        hist_res = await client.get("/api/v1/generation/history?generation_type=video&limit=5")
        print(f"History Status: {hist_res.status_code}")
        assert hist_res.status_code == 200
        jobs = hist_res.json()["data"]
        print(f"Retrieved {len(jobs)} recent video generation records.")
        for j in jobs[:3]:
            print(f"  Job {j['id']}: status={j['status']}, prompt={j.get('input_params', {}).get('prompt')}")

        print("\n=== ALL VIDEO API ENDPOINT TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    asyncio.run(run_video_api_tests())
