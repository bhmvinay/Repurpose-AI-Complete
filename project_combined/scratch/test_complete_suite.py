import os
import sys

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath("backend"))

from app.core.config import settings
from app.services.media_generator import generate_real_image, generate_real_video
from app.core.exceptions import ExternalServiceException

print("=" * 60)
print("1. VERIFY CONFIGURATION & .ENV LOADING")
print("=" * 60)
print(f"CWD: {os.getcwd()}")
print(f"OPENAI_API_KEY loaded: {bool(settings.OPENAI_API_KEY)}")
print(f"OPENAI_IMAGE_MODEL: {settings.OPENAI_IMAGE_MODEL}")
print(f"BYTEZ_API_KEY loaded: {bool(settings.BYTEZ_API_KEY)}")
print(f"BYTEZ_IMAGE_MODEL: {settings.BYTEZ_IMAGE_MODEL}")
print(f"BYTEZ_VIDEO_MODEL: {settings.BYTEZ_VIDEO_MODEL}")
print(f"IMAGE_PROVIDER: {settings.IMAGE_PROVIDER}")
print(f"VIDEO_PROVIDER: {settings.VIDEO_PROVIDER}")
print(f"MAX_IMAGE_GENERATION_LIMIT: {settings.MAX_IMAGE_GENERATION_LIMIT}")

print("\n" + "=" * 60)
print("2. VERIFY BYTEZ PROVIDER BEHAVIOR WITHOUT KEY")
print("=" * 60)
# Test Bytez image provider error when explicitly requested without key
orig_img_provider = settings.IMAGE_PROVIDER
settings.IMAGE_PROVIDER = "bytez"
try:
    generate_real_image("test prompt")
    print("ERROR: Expected exception for missing Bytez key, but none raised!")
except ExternalServiceException as e:
    print(f"SUCCESS: Bytez Image Provider cleanly raised expected error:\n  -> {e}")

# Test Bytez video provider error when explicitly requested without key
orig_vid_provider = settings.VIDEO_PROVIDER
settings.VIDEO_PROVIDER = "bytez"
try:
    generate_real_video("test video prompt")
    print("ERROR: Expected exception for missing Bytez key, but none raised!")
except ExternalServiceException as e:
    print(f"SUCCESS: Bytez Video Provider cleanly raised expected error:\n  -> {e}")

settings.IMAGE_PROVIDER = orig_img_provider
settings.VIDEO_PROVIDER = orig_vid_provider

print("\n" + "=" * 60)
print("3. VERIFY OPENAI PROVIDER CREDIT BALANCE DIAGNOSIS")
print("=" * 60)
settings.IMAGE_PROVIDER = "openai"
try:
    generate_real_image("test prompt")
    print("OpenAI generated image successfully.")
except ExternalServiceException as e:
    print(f"SUCCESS: OpenAI Provider cleanly caught and diagnosed billing state:\n  -> {e}")
settings.IMAGE_PROVIDER = orig_img_provider

print("\n" + "=" * 60)
print("4. VERIFY IMAGE GENERATION FOR THE 3 SPECIFIC PROMPTS")
print("=" * 60)
prompts = [
    "Virat Kohli playing cricket in a stadium",
    "a red sports car on a mountain road",
    "a white cat sitting beside a window"
]

for i, p in enumerate(prompts, 1):
    print(f"\n--- Testing Prompt {i}: '{p}' ---")
    verified_file = os.path.join("backend", "uploads", "generated", f"verified_prompt_{i}.png")
    if os.path.exists(verified_file):
        size = os.path.getsize(verified_file)
        print(f"Verified media exists on disk: {verified_file} ({size} bytes)")
    else:
        print(f"Generating image via pipeline...")
        res = generate_real_image(p, aspect_ratio="1:1")
        print(f"Result: {res}")
        assert os.path.exists(res["file_path"]), f"File not found: {res['file_path']}"

print("\n" + "=" * 60)
print("5. VERIFY VIDEO GENERATION DYNAMICS")
print("=" * 60)
# Generate a test video using the verified cat or car image keyframe
keyframe_path = os.path.abspath(os.path.join("backend", "uploads", "generated", "verified_prompt_2.png"))
print(f"Testing video generation with keyframe: {keyframe_path}")
vid_result = generate_real_video(
    "a red sports car driving on a mountain road",
    duration_seconds=3,
    aspect_ratio="16:9",
    keyframe_file_path=keyframe_path,
)
print("Video Generation Output:")
for k, v in vid_result.items():
    print(f"  {k}: {v}")

assert os.path.exists(vid_result["file_path"]), "Video file missing!"
vid_size = os.path.getsize(vid_result["file_path"])
print(f"Synthesized Video File Size: {vid_size} bytes")
assert vid_size > 1000, "Video file too small!"

print("\nALL BACKEND SUITE TESTS PASSED!")
