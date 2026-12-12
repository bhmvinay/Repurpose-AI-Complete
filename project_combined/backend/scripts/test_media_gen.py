import sys
import os
import io
import time

# Ensure stdout handles UTF-8 safely on Windows
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.media_generator import generate_real_image, generate_real_video

print("=== 1. Testing generate_real_image from prompt ===")
try:
    img_res = generate_real_image("A majestic futuristic neon cityscape at sunset", aspect_ratio="16:9")
    print(f"Image generation succeeded: {img_res['provider']}")
    assert os.path.exists(img_res["file_path"]), "Image file does not exist"
    assert os.path.getsize(img_res["file_path"]) > 1000, "Image file too small"
    print(f"Verified Image File: {img_res['file_path']}, Size: {os.path.getsize(img_res['file_path'])} bytes")
except Exception as e:
    print(f"Image generation failed: {e}")
    sys.exit(1)

print("\n=== 2. Testing generate_real_video using AI Keyframe ===")
try:
    vid_res1 = generate_real_video(
        prompt="A majestic futuristic neon cityscape at sunset",
        duration_seconds=4,
        aspect_ratio="16:9",
        keyframe_file_path=img_res["file_path"]
    )
    print(f"Keyframe video synthesis succeeded: {vid_res1['provider']}")
    assert os.path.exists(vid_res1["file_path"]), "Video file does not exist"
    assert os.path.getsize(vid_res1["file_path"]) > 5000, "Video file too small"
    print(f"Verified MP4 Video File: {vid_res1['file_path']}, Size: {os.path.getsize(vid_res1['file_path'])} bytes")
except Exception as e:
    print(f"Video synthesis with keyframe failed: {e}")
    sys.exit(1)

print("\n=== 3. Testing generate_real_video standalone from prompt ===")
print("Waiting 45s for free-tier serverless rate limit window...")
time.sleep(45)

try:
    vid_res2 = generate_real_video(
        prompt="Crystal clear mountain river flowing through autumn forest",
        duration_seconds=4,
        aspect_ratio="16:9"
    )
    print(f"Standalone video synthesis succeeded: {vid_res2['provider']}")
    assert os.path.exists(vid_res2["file_path"]), "Video file does not exist"
    assert os.path.getsize(vid_res2["file_path"]) > 5000, "Video file too small"
    print(f"Verified MP4 Video File: {vid_res2['file_path']}, Size: {os.path.getsize(vid_res2['file_path'])} bytes")
except Exception as e:
    print(f"Standalone video synthesis failed: {e}")
    sys.exit(1)

print("\nALL MEDIA GENERATION TESTS PASSED SUCCESSFULLY!")
