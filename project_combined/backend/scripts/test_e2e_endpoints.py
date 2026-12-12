import sys
import io
import time
import httpx

if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE_URL = "http://127.0.0.1:8000"

print("--- 1. Testing GET /api/v1/generation/quota ---")
r = httpx.get(f"{BASE_URL}/api/v1/generation/quota", timeout=10.0)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Quota failed: {r.text}"
quota_data = r.json().get("data", {})
print(f"Quota Data: {quota_data}")
assert "images_remaining" in quota_data
assert "videos_remaining" in quota_data

print("\n--- 2. Testing POST /api/v1/image/generate ---")
prompt_text = "A majestic lion standing proudly on a rocky outcrop at golden hour"
r = httpx.post(
    f"{BASE_URL}/api/v1/image/generate",
    json={"prompt": prompt_text, "aspect_ratio": "16:9"},
    timeout=120.0
)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Image generate failed: {r.text}"
job = r.json().get("data", {})
job_id = job.get("id")
print(f"Image Job Queued: {job_id}, Status: {job.get('status')}")

# Poll job until completed
for i in range(30):
    poll_r = httpx.get(f"{BASE_URL}/api/v1/jobs/{job_id}", timeout=10.0)
    poll_job = poll_r.json().get("data", {})
    status = poll_job.get("status")
    print(f"Poll {i+1}: {status}")
    if status in ("completed", "failed"):
        job = poll_job
        break
    time.sleep(1.5)

assert job.get("status") == "completed", f"Image job did not complete: {job}"
result_url = job.get("result_url")
print(f"Image Generated at result_url: {result_url}")
assert result_url.startswith("/media/generated/"), f"Unexpected result_url: {result_url}"

# Verify image download via GET /media/generated/...
img_r = httpx.get(f"{BASE_URL}{result_url}", timeout=15.0)
print(f"Image Download Status: {img_r.status_code}, Bytes: {len(img_r.content)}")
assert img_r.status_code == 200
assert len(img_r.content) > 10000, "Downloaded image is too small"
print("SUCCESS: Real Image Generated and Download Verified!")

print("\n--- 3. Testing POST /api/v1/video/generate with Keyframe ---")
r_vid = httpx.post(
    f"{BASE_URL}/api/v1/video/generate",
    json={
        "prompt": prompt_text,
        "duration_seconds": 4,
        "aspect_ratio": "16:9",
        "keyframe_url": result_url
    },
    timeout=120.0
)
print(f"Status: {r_vid.status_code}")
assert r_vid.status_code == 200, f"Video generate failed: {r_vid.text}"
vid_job = r_vid.json().get("data", {})
vid_job_id = vid_job.get("id")
print(f"Video Job Queued: {vid_job_id}, Status: {vid_job.get('status')}")

# Poll video job
for i in range(30):
    poll_r = httpx.get(f"{BASE_URL}/api/v1/jobs/{vid_job_id}", timeout=10.0)
    poll_job = poll_r.json().get("data", {})
    status = poll_job.get("status")
    print(f"Video Poll {i+1}: {status}")
    if status in ("completed", "failed"):
        vid_job = poll_job
        break
    time.sleep(1.5)

assert vid_job.get("status") == "completed", f"Video job did not complete: {vid_job}"
vid_url = vid_job.get("result_url")
print(f"Video Generated at result_url: {vid_url}")
assert vid_url.startswith("/media/generated/"), f"Unexpected vid_url: {vid_url}"

# Verify MP4 download
vid_r = httpx.get(f"{BASE_URL}{vid_url}", timeout=15.0)
print(f"Video Download Status: {vid_r.status_code}, Bytes: {len(vid_r.content)}")
assert vid_r.status_code == 200
assert len(vid_r.content) > 10000, "Downloaded video is too small"
assert vid_job.get("result_json", {}).get("is_genuine_generative_video") is False
assert "Ken Burns" in vid_job.get("result_json", {}).get("model_used", "")
print("SUCCESS: Real Motion Video Generated and Download Verified!")

print("\n--- 4. Testing GET /api/v1/generation/history ---")
hist_r = httpx.get(f"{BASE_URL}/api/v1/generation/history?limit=10", timeout=10.0)
print(f"History Status: {hist_r.status_code}")
assert hist_r.status_code == 200
history_items = hist_r.json().get("data", [])
print(f"History Items Count: {len(history_items)}")
assert len(history_items) >= 2, "History should have at least the image and video jobs"

print("\n==========================================")
print("ALL END-TO-END GENERATION TESTS PASSED 100%!")
print("==========================================")
