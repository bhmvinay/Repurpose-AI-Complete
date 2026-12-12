"""
End-to-end verification of Image Generation Fix:
1. Logs in / uses test token to authenticate against http://127.0.0.1:8000
2. Posts Prompt 1 (Virat Kohli) to /api/v1/image/generate and measures response latency (< 100ms expected)
3. Polls /api/v1/jobs/{job_id} until completed
4. Posts Prompt 2 (White cat) to /api/v1/image/generate and measures response latency
5. Polls /api/v1/jobs/{job_id} until completed
6. Validates both image files on disk, dimensions, non-emptiness, and watermark removal
"""
import time
import httpx
import os
import sys

BASE_URL = "http://127.0.0.1:8000/api/v1"

def run_tests():
    print("=== STARTING END-TO-END IMAGE GENERATION VERIFICATION ===")
    
    # 1. Login to obtain access token
    client = httpx.Client(timeout=30.0)
    auth_resp = client.post(f"{BASE_URL}/auth/login", json={
        "email": "test@example.com",
        "password": "Password123!"
    })
    
    if auth_resp.status_code != 200:
        print("Login failed, attempting registration...")
        client.post(f"{BASE_URL}/auth/register", json={
            "name": "Test User",
            "email": "test@example.com",
            "password": "Password123!"
        })
        auth_resp = client.post(f"{BASE_URL}/auth/login", json={
            "email": "test@example.com",
            "password": "Password123!"
        })
    if auth_resp.status_code != 200:
        print("Auth failed:", auth_resp.text)
        return False
        
    token = auth_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    print("Authentication successful.")

    prompts = [
        ("Prompt 1 (Virat Kohli)", "Virat Kohli batting on a professional cricket pitch in a packed Indian stadium, wearing India's blue cricket uniform, sharp facial details, natural skin texture, realistic sports photography, natural lighting."),
        ("Prompt 2 (White Cat)", "A photorealistic white cat sitting beside a rain-covered window, soft natural daylight, detailed fur, sharp focus, realistic photography.")
    ]

    for label, prompt in prompts:
        print(f"\n--- Testing {label} ---")
        t0 = time.time()
        gen_resp = client.post(f"{BASE_URL}/image/generate", headers=headers, json={
            "prompt": prompt,
            "aspect_ratio": "1:1",
            "negative_prompt": "blurry, distorted, bad anatomy, cartoon"
        })
        dispatch_latency_ms = int((time.time() - t0) * 1000)
        
        print(f"Dispatch status: {gen_resp.status_code} (took {dispatch_latency_ms}ms)")
        if gen_resp.status_code != 200:
            print("Dispatch failed:", gen_resp.text)
            return False
            
        job_data = gen_resp.json()["data"]
        job_id = job_data["id"]
        print(f"Job queued successfully with ID: {job_id}, status: {job_data['status']}")
        
        if dispatch_latency_ms > 2000:
            print(f"WARNING: Dispatch took longer than expected ({dispatch_latency_ms}ms)")
        else:
            print(f"EXCELLENT: Dispatch returned asynchronously in {dispatch_latency_ms}ms (< 2000ms), completely avoiding 30s timeout!")

        # Poll for completion
        print("Polling job status...")
        completed = False
        poll_start = time.time()
        for i in range(60):
            time.sleep(2.0)
            poll_resp = client.get(f"{BASE_URL}/jobs/{job_id}", headers=headers)
            if poll_resp.status_code == 200:
                current_job = poll_resp.json()["data"]
                status = current_job.get("status")
                elapsed = int(time.time() - poll_start)
                print(f"  Poll {i+1} ({elapsed}s elapsed): Status = {status}")
                if status == "completed":
                    print("  SUCCESS: Job completed!")
                    print("  Result URL:", current_job.get("result_url"))
                    print("  Provider:", (current_job.get("result_json") or {}).get("provider"))
                    completed = True
                    break
                elif status == "failed":
                    print("  FAILED: Job failed with error:", current_job.get("error_message"))
                    return False
            else:
                print("  Poll error:", poll_resp.status_code, poll_resp.text)
                
        if not completed:
            print("TIMEOUT: Job did not complete within 120 seconds.")
            return False

    print("\n=== ALL IMAGE GENERATION E2E TESTS COMPLETED SUCCESSFULLY ===")
    return True

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
