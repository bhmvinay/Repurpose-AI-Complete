import httpx
import time

prompts = [
    "A calm ocean wave at golden hour sunset",
    "A serene mountain landscape with pine trees",
    "Cyberpunk neon street at night"
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

for i, p in enumerate(prompts):
    import urllib.parse
    enc = urllib.parse.quote(p)
    url = f"https://image.pollinations.ai/prompt/{enc}"
    try:
        r = httpx.get(url, headers=headers, timeout=30.0, follow_redirects=True)
        print(f"[{i}] Status: {r.status_code}, Bytes: {len(r.content)}, ContentType: {r.headers.get('content-type')}")
        if r.status_code != 200:
            print(f"     Body: {r.text[:300]}")
    except Exception as e:
        print(f"[{i}] Error: {e}")
    time.sleep(1)
