import os
import sys
import json
from pathlib import Path
import httpx

# Ensure paths
backend_dir = Path(__file__).resolve().parent.parent / "backend"
env_path = backend_dir / ".env"

def mask_token(token: str) -> str:
    if not token:
        return "<EMPTY>"
    if len(token) <= 8:
        return f"{token[:2]}***{token[-2:]} (len: {len(token)})"
    return f"{token[:4]}...{token[-4:]} (len: {len(token)})"

def check_env_file():
    print("=== Step 1: Checking backend/.env File ===")
    if not env_path.exists():
        print(f"ERROR: {env_path} does not exist!")
        return None

    raw_token = None
    with open(env_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            stripped = line.strip()
            if stripped.startswith("REPLICATE_API_TOKEN="):
                parts = stripped.split("=", 1)
                val = parts[1]
                raw_token = val
                print(f"Found line {line_num}: REPLICATE_API_TOKEN=[CONFIGURED]")
                print(f"Masked Token: {mask_token(val)}")
                if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                    print("WARNING: Token is enclosed in quotes.")
                if val != val.strip():
                    print("WARNING: Token has leading or trailing whitespace.")
                break

    if not raw_token:
        print("ERROR: REPLICATE_API_TOKEN was not found in backend/.env!")
        return None

    clean_token = raw_token.strip().strip('"').strip("'")
    return clean_token

def test_replicate_account(token: str):
    print("\n=== Step 2: Testing Replicate Account Authentication ===")
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "RepurposeAI-Verification/1.0"
    }
    
    # 1. Test /v1/account
    try:
        resp = httpx.get("https://api.replicate.com/v1/account", headers=headers, timeout=15)
        print(f"GET https://api.replicate.com/v1/account -> HTTP Status: {resp.status_code}")
        if resp.status_code == 200:
            acc = resp.json()
            print("Authentication Successful!")
            print(f"  Account Type: {acc.get('type')}")
            print(f"  Username: {acc.get('username')}")
            print(f"  Account Name: {acc.get('name')}")
        elif resp.status_code == 401:
            print("Authentication Failed (HTTP 401): Invalid or unauthorized API token.")
            print("Response:", resp.text)
            return False
        elif resp.status_code == 402:
            print("Billing Required (HTTP 402): Insufficient credits or payment method required.")
            print("Response:", resp.text)
            return False
        else:
            print(f"Unexpected response ({resp.status_code}):", resp.text)
            return False
    except Exception as exc:
        print("Network / Connection error:", str(exc))
        return False

    # 2. Test model access /v1/models/minimax/video-01
    print("\n=== Step 3: Verifying Model Access (minimax/video-01) ===")
    try:
        resp_model = httpx.get("https://api.replicate.com/v1/models/minimax/video-01", headers=headers, timeout=15)
        print(f"GET https://api.replicate.com/v1/models/minimax/video-01 -> HTTP Status: {resp_model.status_code}")
        if resp_model.status_code == 200:
            model_info = resp_model.json()
            print(f"Model Name: {model_info.get('name')}")
            print(f"Owner: {model_info.get('owner')}")
            print(f"Run Count: {model_info.get('run_count')}")
            print(f"Visibility: {model_info.get('visibility')}")
            latest_version = model_info.get('latest_version', {})
            if latest_version:
                print(f"Latest Version ID: {latest_version.get('id')}")
                schema = latest_version.get("openapi_schema", {}).get("components", {}).get("schemas", {}).get("Input", {})
                props = schema.get("properties", {})
                print(f"Documented Input Parameters: {list(props.keys())}")
            return True
        else:
            print(f"Model lookup failed ({resp_model.status_code}): {resp_model.text}")
            return False
    except Exception as exc:
        print("Model check error:", str(exc))
        return False

if __name__ == "__main__":
    token = check_env_file()
    if token:
        valid = test_replicate_account(token)
        print(f"\nFinal Token Validation Result: {'VALID' if valid else 'INVALID'}")
    else:
        print("\nCould not proceed without token.")
