import os
import sys

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath("backend"))

from app.services.media_generator import generate_real_image, generate_real_video

def test():
    print("Testing generate_real_image...")
    img_res = generate_real_image("A futuristic electric sports car in neon city", aspect_ratio="16:9")
    print("Image Result:", img_res)
    assert os.path.exists(img_res["file_path"]), "Image file does not exist on disk!"
    assert os.path.getsize(img_res["file_path"]) > 1000, "Image file too small!"
    print("Image generation passed! File size:", os.path.getsize(img_res["file_path"]), "bytes")

    print("\nTesting generate_real_video (AI motion video)...")
    vid_res = generate_real_video("A golden eagle soaring over snow mountains", duration_seconds=4, aspect_ratio="16:9")
    print("Video Result:", vid_res)
    video_path = vid_res["file_path"]
    assert os.path.exists(video_path), f"Video file {video_path} does not exist on disk!"
    assert os.path.getsize(video_path) > 1000, "Video file too small!"
    print("Video generation passed! File size:", os.path.getsize(video_path), "bytes")
    print("\nAll media generation tests PASSED successfully!")

if __name__ == "__main__":
    test()
