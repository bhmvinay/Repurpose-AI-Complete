import os
import sys
import time
from pathlib import Path
import httpx

backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.core.config import settings

def run_test():
    token = settings.REPLICATE_API_TOKEN.strip()
    if not token:
        # Also try reading from backend/.env directly if settings wasn't refreshed
        env_path = backend_dir / ".env"
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip().startswith("REPLICATE_API_TOKEN="):
                        token = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
                        break

    if not token:
        print("FAIL: REPLICATE_API_TOKEN is empty.")
        return

    print("=== Step 1: Testing Prediction Creation on minimax/video-01 ===")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    create_url = "https://api.replicate.com/v1/models/minimax/video-01/predictions"
    test_prompt = "A high-speed red sports car drifting smoothly along a winding coastal cliff highway at golden hour."
    payload = {
        "input": {
            "prompt": test_prompt,
            "prompt_optimizer": True,
        }
    }

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(create_url, headers=headers, json=payload)
        print(f"POST {create_url} -> Status Code: {resp.status_code}")
        
        if resp.status_code == 401:
            print("HTTP 401: Unauthorized. Token is invalid or revoked.")
            print("Response:", resp.text)
            return
        elif resp.status_code == 402:
            print("HTTP 402: Payment Required / Insufficient Credits.")
            print("Detailed Provider Error:", resp.text)
            return
        elif resp.status_code == 429:
            print("HTTP 429: Rate Limit Exceeded.")
            print("Detailed Provider Error:", resp.text)
            return
        elif resp.status_code not in (200, 201):
            print(f"HTTP {resp.status_code}: Error creating prediction.")
            print("Detailed Provider Error:", resp.text)
            return

        pred_data = resp.json()
        pred_id = pred_data.get("id")
        status = pred_data.get("status")
        poll_url = pred_data.get("urls", {}).get("get") or f"https://api.replicate.com/v1/predictions/{pred_id}"
        print(f"Prediction successfully queued! ID: {pred_id}, Initial Status: {status}")

    print("\n=== Step 2: Polling Prediction Status Until Complete ===")
    start_time = time.time()
    video_url = None
    with httpx.Client(timeout=30.0) as client:
        while True:
            elapsed = int(time.time() - start_time)
            if elapsed > 300:
                print("Generation timed out after 300s.")
                return

            time.sleep(4.0)
            poll_resp = client.get(poll_url, headers=headers)
            if poll_resp.status_code != 200:
                print(f"Warning: Poll status {poll_resp.status_code}")
                continue

            poll_json = poll_resp.json()
            curr_status = poll_json.get("status")
            print(f"[{elapsed}s elapsed] Status: {curr_status}")

            if curr_status == "succeeded":
                out = poll_json.get("output")
                if isinstance(out, list) and out:
                    video_url = out[0]
                elif isinstance(out, str):
                    video_url = out
                break
            elif curr_status in ("failed", "canceled"):
                print(f"Prediction {curr_status}! Error detail:", poll_json.get("error"))
                return

    print("\n=== Step 3: Downloading & Verifying Output Video File ===")
    print("Video output URL:", video_url)
    output_dir = backend_dir / "uploads" / "generated"
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / f"test_replicate_{pred_id}.mp4"

    with httpx.Client(timeout=120.0, follow_redirects=True) as dl_client:
        dl_resp = dl_client.get(video_url)
        print(f"Download HTTP Status: {dl_resp.status_code}")
        if dl_resp.status_code == 200:
            with open(out_file, "wb") as f:
                f.write(dl_resp.content)
            file_size = os.path.getsize(out_file)
            print(f"Saved video to: {out_file}")
            print(f"Verified Real Video File Size: {file_size} bytes ({round(file_size / (1024*1024), 2)} MB)")
            assert file_size > 100000, "File is too small to be a genuine video"
            print("SUCCESS: Genuine AI generative video successfully generated and verified!")
        else:
            print("Failed to download video:", dl_resp.text[:200])

if __name__ == "__main__":
    run_test()
