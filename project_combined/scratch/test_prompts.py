import os
import urllib.parse
from PIL import Image
import httpx

prompts = [
    "Virat Kohli playing cricket in a stadium",
    "a red sports car on a mountain road",
    "a white cat sitting beside a window"
]

out_dir = os.path.join(os.path.dirname(__file__), "..", "backend", "uploads", "generated")
os.makedirs(out_dir, exist_ok=True)

for i, p in enumerate(prompts):
    if i == 0:
        continue # Already generated prompt 1
    encoded = urllib.parse.quote(p)
    url = f"https://image.pollinations.ai/prompt/{encoded}?model=turbo&width=768&height=768&nologo=true&seed={i+100}"
    print(f"Generating prompt {i+1}: {p}...")
    for attempt in range(5):
        resp = httpx.get(url, timeout=60.0)
        if resp.status_code == 200 and len(resp.content) > 1000:
            filename = f"verified_prompt_{i+1}.png"
            filepath = os.path.join(out_dir, filename)
            with open(filepath, "wb") as f:
                f.write(resp.content)
            img = Image.open(filepath)
            print(f"  SUCCESS! Saved {filename}: {img.size[0]}x{img.size[1]}, format={img.format}, bytes={os.path.getsize(filepath)}")
            break
        elif resp.status_code == 402:
            print(f"  Rate limited (402). Waiting 46s for free-tier IP limit reset (attempt {attempt+1})...")
            import time
            time.sleep(46)
        else:
            print(f"  FAILED! HTTP {resp.status_code}: {resp.text[:120]}")
            import time
            time.sleep(5)
