import sys
import time
import httpx

BASE_URL = "http://127.0.0.1:8000"

print("==================================================")
print("   E2E TESTING AI VIDEO EDITOR BACKEND PIPELINE   ")
print("==================================================")

# 1. Test Voices
print("\n[1] Testing GET /api/v1/video-editor/ai/voices ...")
r = httpx.get(f"{BASE_URL}/api/v1/video-editor/ai/voices", timeout=10.0)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Voices failed: {r.text}"
voices = r.json().get("data", [])
print(f"PASS: Found {len(voices)} neural voices.")

# 2. Test Voiceover Generation
print("\n[2] Testing POST /api/v1/video-editor/ai/voiceover ...")
r = httpx.post(
    f"{BASE_URL}/api/v1/video-editor/ai/voiceover",
    json={"text": "Welcome to the upgraded AI Video Studio. Create viral clips effortlessly.", "voice": "en-US-ChristopherNeural"},
    timeout=30.0,
)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Voiceover failed: {r.text}"
vo_data = r.json().get("data", {})
audio_url = vo_data.get("audio_url")
print(f"PASS: AI Voiceover generated at {audio_url}")

# Verify audio file download
r_audio = httpx.get(f"{BASE_URL}{audio_url}", timeout=10.0)
assert r_audio.status_code == 200 and len(r_audio.content) > 1000
print(f"PASS: Audio download verified ({len(r_audio.content)} bytes).")

# 3. Test Trim Operation
print("\n[3] Testing POST /api/v1/video-editor/process/trim ...")
sample_video = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4"
r = httpx.post(
    f"{BASE_URL}/api/v1/video-editor/process/trim",
    json={"video_url": sample_video, "start_time": 0.0, "end_time": 3.0},
    timeout=60.0,
)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Trim failed: {r.text}"
trim_data = r.json().get("data", {})
trimmed_url = trim_data.get("output_url")
print(f"PASS: Trimmed clip created at {trimmed_url} (duration: {trim_data.get('duration')}s)")

# 4. Test Speed Operation
print("\n[4] Testing POST /api/v1/video-editor/process/speed ...")
r = httpx.post(
    f"{BASE_URL}/api/v1/video-editor/process/speed",
    json={"video_url": trimmed_url, "speed": 1.5},
    timeout=60.0,
)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Speed failed: {r.text}"
speed_data = r.json().get("data", {})
speed_url = speed_data.get("output_url")
print(f"PASS: Speed adjusted (1.5x) at {speed_url}")

# 5. Test Freeze Frame
print("\n[5] Testing POST /api/v1/video-editor/process/freeze-frame ...")
r = httpx.post(
    f"{BASE_URL}/api/v1/video-editor/process/freeze-frame",
    json={"video_url": trimmed_url, "timestamp": 1.0, "duration": 2.0},
    timeout=60.0,
)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Freeze frame failed: {r.text}"
freeze_data = r.json().get("data", {})
print(f"PASS: Freeze frame created at {freeze_data.get('output_url')}")

# 6. Test Project Draft Creation & Retrieval
print("\n[6] Testing POST /api/v1/video-editor/projects ...")
r = httpx.post(
    f"{BASE_URL}/api/v1/video-editor/projects",
    json={
        "title": "Automated E2E Test Project",
        "aspect_ratio": "9:16",
        "resolution": "1080p",
        "fps": 30,
        "timeline_data": {"test": True, "clips": [{"sourceUrl": trimmed_url, "trimStart": 0, "trimEnd": 3}]},
    },
    timeout=10.0,
)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Project creation failed: {r.text}"
project_data = r.json().get("data", {})
project_id = project_data.get("id")
print(f"PASS: Project created with ID {project_id}")

print("\n[7] Testing GET /api/v1/video-editor/projects ...")
r = httpx.get(f"{BASE_URL}/api/v1/video-editor/projects", timeout=10.0)
print(f"Status: {r.status_code}")
assert r.status_code == 200
projects = r.json().get("data", [])
assert any(p["id"] == project_id for p in projects)
print(f"PASS: Found project in list ({len(projects)} total projects).")

# 7. Test Composition Export Pipeline
print("\n[8] Testing POST /api/v1/video-editor/export ...")
r = httpx.post(
    f"{BASE_URL}/api/v1/video-editor/export",
    json={
        "project_id": project_id,
        "timeline_data": {
            "aspectRatio": "9:16",
            "reframeMode": "blur",
            "brightness": 105,
            "contrast": 110,
            "saturation": 120,
            "clips": [
                {"sourceUrl": trimmed_url, "trimStart": 0.0, "trimEnd": 2.5, "speed": 1.0}
            ],
        },
        "resolution": "720p",
        "fps": 30,
        "quality": "medium",
        "format": "mp4",
    },
    timeout=15.0,
)
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Export queue failed: {r.text}"
job_id = r.json().get("data", {}).get("job_id")
print(f"PASS: Export Job Queued with ID {job_id}")

# Poll Export Job
print(f"Polling export status for job {job_id}...")
final_export_url = None
for i in range(30):
    poll_r = httpx.get(f"{BASE_URL}/api/v1/video-editor/export/status/{job_id}", timeout=10.0)
    status_data = poll_r.json().get("data", {})
    st = status_data.get("status")
    prog = status_data.get("progress")
    print(f"Poll {i+1}: {st} ({prog}%)")
    if st == "completed":
        final_export_url = status_data.get("output_url")
        break
    elif st == "failed":
        raise RuntimeError(f"Export failed: {status_data.get('error')}")
    time.sleep(2.0)

assert final_export_url, "Export did not finish with output_url"
print(f"PASS: Composition Export Rendered to: {final_export_url}")

# Verify download of finished composition
r_dl = httpx.get(f"{BASE_URL}{final_export_url}", timeout=15.0)
assert r_dl.status_code == 200 and len(r_dl.content) > 10000
print(f"PASS: Exported video downloaded successfully ({len(r_dl.content)} bytes).")

print("\n==================================================")
print("   ALL VIDEO EDITOR E2E PIPELINES PASSED 100%!    ")
print("==================================================")
