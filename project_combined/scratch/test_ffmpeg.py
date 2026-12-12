import os
import subprocess
import imageio_ffmpeg
from PIL import Image, ImageDraw

def test_motion_video():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    print("Found FFmpeg:", ffmpeg_exe)
    
    # Create test image 1024x576
    img = Image.new("RGB", (1024, 576), color=(20, 30, 60))
    d = ImageDraw.Draw(img)
    d.rectangle([100, 100, 924, 476], outline=(255, 200, 50), width=4)
    d.text((350, 260), "Real AI Motion Video Test", fill=(255, 255, 255))
    
    os.makedirs("scratch", exist_ok=True)
    img_path = os.path.abspath("scratch/test_img.png")
    out_mp4 = os.path.abspath("scratch/test_video.mp4")
    img.save(img_path)
    
    # Ken Burns zoompan filter
    # 5 seconds, 25 fps = 125 frames
    vf = "zoompan=z='min(zoom+0.0015,1.25)':d=125:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1024x576:fps=25"
    cmd = [
        ffmpeg_exe, "-y",
        "-loop", "1",
        "-i", img_path,
        "-t", "5",
        "-vf", vf,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        out_mp4
    ]
    
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print("Return code:", proc.returncode)
    if proc.returncode != 0:
        print("Error:", proc.stderr)
    else:
        print("Success! File size:", os.path.getsize(out_mp4), "bytes")

if __name__ == "__main__":
    test_motion_video()
