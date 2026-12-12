import asyncio
import os
import sys
import httpx

BASE_URL = "http://127.0.0.1:8000"

async def test_all():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=120.0) as client:
        print("=== 1. Testing Health ===")
        r = await client.get("/health")
        print("Health status:", r.status_code, r.json())
        assert r.status_code == 200

        print("\n=== 2. Testing Media Upload (Video & Photo) ===")
        # Test uploading a sample video
        sample_path = "uploads/samples/sample_video.mp4"
        with open(sample_path, "rb") as f:
            v_bytes = f.read()
        r = await client.post(
            "/api/v1/video-editor/upload",
            files={"file": ("test_upload_clip.mp4", v_bytes, "video/mp4")},
        )
        print("Upload video response:", r.status_code, r.json()["data"])
        assert r.status_code == 200
        uploaded_video_url = r.json()["data"]["file_url"]

        # Test uploading an image (photo)
        from PIL import Image
        import io
        buf = io.BytesIO()
        test_img = Image.new("RGB", (640, 360), color=(124, 58, 237))
        test_img.save(buf, format="JPEG")
        img_bytes = buf.getvalue()
        # Also persist sample_thumb.jpg for permanent sample thumbnail
        test_img.save("uploads/samples/sample_thumb.jpg", format="JPEG")

        r = await client.post(
            "/api/v1/video-editor/upload",
            files={"file": ("test_photo.jpg", img_bytes, "image/jpeg")},
        )
        print("Upload photo response:", r.status_code, r.json()["data"])
        assert r.status_code == 200
        uploaded_photo_url = r.json()["data"]["file_url"]

        print("\n=== 3. Testing Trim Clip ===")
        r = await client.post(
            "/api/v1/video-editor/process/trim",
            json={"video_url": uploaded_video_url, "start_time": 0.5, "end_time": 3.5},
        )
        print("Trim response:", r.status_code, r.json()["data"])
        assert r.status_code == 200
        trimmed_url = r.json()["data"]["output_url"]

        print("\n=== 4. Testing Reverse Video ===")
        r = await client.post(
            "/api/v1/video-editor/process/reverse",
            json={"video_url": trimmed_url},
        )
        print("Reverse response:", r.status_code, r.json()["data"])
        assert r.status_code == 200

        print("\n=== 5. Testing Freeze Frame ===")
        r = await client.post(
            "/api/v1/video-editor/process/freeze-frame",
            json={"video_url": trimmed_url, "timestamp": 1.0, "duration": 2.0},
        )
        print("Freeze frame response:", r.status_code, r.json()["data"])
        assert r.status_code == 200

        print("\n=== 6. Testing Silence Auto-Removal ===")
        r = await client.post(
            "/api/v1/video-editor/process/remove-silence",
            json={"video_url": uploaded_video_url, "threshold_db": -25.0, "min_duration": 0.3},
        )
        print("Silence removal response:", r.status_code, r.json()["data"])
        assert r.status_code == 200

        print("\n=== 7. Testing Speech-to-Text (Auto AI Captions) ===")
        r = await client.post(
            "/api/v1/video-editor/ai/transcribe",
            json={"video_url": uploaded_video_url},
        )
        print("Transcribe response:", r.status_code, "Subtitles count:", len(r.json()["data"]["subtitles"]))
        assert r.status_code == 200
        subtitles = r.json()["data"]["subtitles"]

        print("\n=== 8. Testing Subtitle Translation (English & Hindi) ===")
        sample_subs = [
            {"id": "s1", "start": 0.0, "end": 3.0, "text": "Welcome to our AI video platform"},
            {"id": "s2", "start": 3.0, "end": 6.0, "text": "Grow your audience with automated clips"},
        ]
        r_hi = await client.post(
            "/api/v1/video-editor/ai/translate-captions",
            json={"subtitles": sample_subs, "target_language": "Hindi"},
        )
        print("Hindi translation response:", r_hi.status_code, "Items:", len(r_hi.json()["data"]))
        assert r_hi.status_code == 200

        r_en = await client.post(
            "/api/v1/video-editor/ai/translate-captions",
            json={"subtitles": sample_subs, "target_language": "English"},
        )
        print("English translation response:", r_en.status_code, "Items:", len(r_en.json()["data"]))
        assert r_en.status_code == 200

        print("\n=== 9. Testing Neural Voiceover Generation ===")
        r = await client.post(
            "/api/v1/video-editor/ai/voiceover",
            json={
                "text": "This is a high quality AI narration synthesized in real time.",
                "voice": "en-US-ChristopherNeural",
            },
        )
        print("Voiceover response:", r.status_code, r.json()["data"])
        assert r.status_code == 200
        voiceover_url = r.json()["data"]["audio_url"]

        print("\n=== 10. Testing Composition Export (MP4) ===")
        export_payload = {
            "resolution": "720p",
            "fps": 30,
            "quality": "high",
            "format": "mp4",
            "timeline_data": {
                "aspectRatio": "9:16",
                "reframeMode": "blur",
                "brightness": 105,
                "contrast": 110,
                "saturation": 115,
                "clips": [
                    {
                        "sourceUrl": uploaded_video_url,
                        "trimStart": 0.0,
                        "trimEnd": 3.0,
                        "speed": 1.0,
                    }
                ],
                "activeVoiceovers": [
                    {
                        "name": "Christopher Neural",
                        "url": voiceover_url,
                        "start": 0.0,
                    }
                ],
                "subtitles": sample_subs,
            },
        }

        r = await client.post("/api/v1/video-editor/export", json=export_payload)
        print("Export trigger response:", r.status_code, r.json()["data"])
        assert r.status_code == 200
        job_id = r.json()["data"]["job_id"]

        print(f"Waiting for export job {job_id} to finish...")
        for _ in range(30):
            await asyncio.sleep(1.0)
            status_r = await client.get(f"/api/v1/video-editor/export/status/{job_id}")
            st = status_r.json()["data"]
            print(f"Status: {st['status']}, progress: {st['progress']}%")
            if st["status"] == "completed":
                print("Export completed successfully! Output URL:", st["output_url"])
                print("Output file exists on disk:", os.path.exists(st["file_path"]))
                print("File size:", os.path.getsize(st["file_path"]), "bytes")
                assert os.path.exists(st["file_path"])
                assert os.path.getsize(st["file_path"]) > 1000
                break
            elif st["status"] == "failed":
                print("Export job failed:", st["error"])
                raise RuntimeError(st["error"])

        print("\nALL 10 TESTS PASSED COMPLETELY AND VERIFIED!")

if __name__ == "__main__":
    asyncio.run(test_all())
