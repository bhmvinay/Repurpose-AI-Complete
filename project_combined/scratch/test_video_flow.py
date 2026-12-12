import os
import sys
import asyncio
from pathlib import Path

# Set up paths
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.core.config import settings
from app.core.exceptions import ExternalServiceException, BadRequestException
from app.services.media_generator import generate_real_video

async def test_text_to_video_without_token():
    print("\n--- Test 1: text_to_video mode without token ---")
    settings.REPLICATE_API_TOKEN = ""
    settings.VIDEO_PROVIDER = "auto"
    try:
        res = generate_real_video(
            prompt="A majestic golden eagle soaring over snow-capped mountains",
            duration_seconds=6,
            aspect_ratio="16:9",
            generation_mode="text_to_video"
        )
        print("UNEXPECTED: Succeeded when token was missing:", res)
        assert False, "Should have raised ExternalServiceException"
    except ExternalServiceException as exc:
        print("SUCCESS: Raised ExternalServiceException as expected:")
        print("  Error message:", str(exc))
        assert "REPLICATE_API_TOKEN" in str(exc)

async def test_text_to_video_with_invalid_token():
    print("\n--- Test 2: text_to_video mode with invalid token ---")
    settings.REPLICATE_API_TOKEN = "r8_invalid_dummy_token_12345"
    settings.VIDEO_PROVIDER = "replicate"
    try:
        res = generate_real_video(
            prompt="A majestic golden eagle soaring over snow-capped mountains",
            duration_seconds=6,
            aspect_ratio="16:9",
            generation_mode="text_to_video"
        )
        print("UNEXPECTED: Succeeded with invalid token:", res)
        assert False, "Should have raised ExternalServiceException for invalid token"
    except ExternalServiceException as exc:
        print("SUCCESS: Handled invalid token cleanly:")
        print("  Error message:", str(exc))
        assert "Replicate" in str(exc) or "token" in str(exc).lower()

async def test_image_motion_mode():
    print("\n--- Test 3: image_motion mode (optional Ken Burns feature) ---")
    settings.REPLICATE_API_TOKEN = ""
    res = generate_real_video(
        prompt="A serene tropical sunset over ocean waves",
        duration_seconds=5,
        aspect_ratio="16:9",
        generation_mode="image_motion"
    )
    print("SUCCESS: Image motion video generated:")
    print("  Video URL:", res.get("video_url"))
    print("  Model used:", res.get("model_used"))
    print("  Is genuine generative:", res.get("is_genuine_generative_video"))
    print("  Disclosure:", res.get("disclosure"))
    assert res.get("is_genuine_generative_video") is False
    assert os.path.exists(res.get("file_path", ""))

async def main():
    print("Running Video Generator Verification Suite...")
    await test_text_to_video_without_token()
    await test_text_to_video_with_invalid_token()
    await test_image_motion_mode()
    print("\n=== ALL TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    asyncio.run(main())
