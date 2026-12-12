import asyncio
import os
import sys

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath("backend"))

import httpx
from app.main import app

async def run_api_tests():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("=" * 60)
        print("1. TEST /api/v1/generation/quota")
        print("=" * 60)
        q_res = await client.get("/api/v1/generation/quota")
        print(f"Quota Status: {q_res.status_code}")
        q_data = q_res.json()["data"]
        for k, v in q_data.items():
            print(f"  {k}: {v}")
        assert q_res.status_code == 200
        assert "bytez_configured" in q_data
        assert "openai_configured" in q_data
        assert "active_image_provider" in q_data
        assert "active_video_mode" in q_data

        print("\n" + "=" * 60)
        print("2. TEST /api/v1/image/generate WITH EXACT PROMPTS")
        print("=" * 60)
        prompts = [
            "Virat Kohli playing cricket in a stadium",
            "a red sports car on a mountain road",
            "a white cat sitting beside a window"
        ]

        for i, prompt in enumerate(prompts, 1):
            print(f"\n--- Submitting Image Generation for Prompt {i}: '{prompt}' ---")
            payload = {
                "prompt": prompt,
                "aspect_ratio": "16:9",
                "negative_prompt": ""
            }
            res = await client.post("/api/v1/image/generate", json=payload)
            print(f"Response Status: {res.status_code}")
            data = res.json()["data"]
            job_id = data["id"]
            print(f"Job ID: {job_id}, Initial Status: {data['status']}")

            # In local mode, Celery task runs eagerly or synchronously
            job_res = await client.get(f"/api/v1/jobs/{job_id}")
            job_data = job_res.json()["data"]
            print(f"Job Final Status: {job_data['status']}")
            print(f"Result URL: {job_data.get('result_url')}")
            print(f"Provider: {job_data.get('result_json', {}).get('provider')}")
            assert job_data["status"] == "completed", f"Job failed: {job_data.get('error_message')}"
            assert job_data.get("result_url"), "Missing result_url in completed job"

            # Check that file exists on disk
            media_path = job_data["result_url"].replace("/media/", "backend/uploads/")
            if not os.path.exists(media_path):
                media_path = job_data["result_url"].replace("/media/", "uploads/")
            assert os.path.exists(media_path), f"File {media_path} does not exist on disk"
            print(f"Verified image on disk: {media_path} ({os.path.getsize(media_path)} bytes)")

        print("\n" + "=" * 60)
        print("3. TEST /api/v1/video/generate")
        print("=" * 60)
        vid_payload = {
            "prompt": "a red sports car on a mountain road",
            "duration_seconds": 3,
            "aspect_ratio": "16:9"
        }
        vid_res = await client.post("/api/v1/video/generate", json=vid_payload)
        print(f"Video Endpoint Status: {vid_res.status_code}")
        vid_job = vid_res.json()["data"]
        vid_job_id = vid_job["id"]

        poll_res = await client.get(f"/api/v1/jobs/{vid_job_id}")
        final_vid = poll_res.json()["data"]
        print(f"Video Final Status: {final_vid['status']}")
        print(f"Video URL: {final_vid.get('result_url')}")
        print(f"Video Model: {final_vid.get('result_json', {}).get('model_used')}")
        print(f"Video Disclosure: {final_vid.get('result_json', {}).get('disclosure')}")
        assert final_vid["status"] == "completed"
        assert final_vid.get("result_url")

        vid_media_path = final_vid["result_url"].replace("/media/", "backend/uploads/")
        if not os.path.exists(vid_media_path):
            vid_media_path = final_vid["result_url"].replace("/media/", "uploads/")
        assert os.path.exists(vid_media_path), f"Video file {vid_media_path} missing"
        print(f"Verified video on disk: {vid_media_path} ({os.path.getsize(vid_media_path)} bytes)")

        print("\n" + "=" * 60)
        print("4. TEST GET /api/v1/generation/history")
        print("=" * 60)
        h_res = await client.get("/api/v1/generation/history?job_type=image&limit=5")
        assert h_res.status_code == 200
        items = h_res.json()["data"]
        print(f"Retrieved {len(items)} image generation history records:")
        for item in items[:3]:
            print(f"  - [{item['status']}] {item['input_params'].get('prompt')[:50]} -> {item.get('result_url')}")

        print("\nALL FASTAPI ASGI SUITE TESTS PASSED!")

if __name__ == "__main__":
    asyncio.run(run_api_tests())
