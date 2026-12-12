"""
Text-to-Video: a two-stage pipeline (there is no open-weights direct
text-to-video model at Stable-Diffusion quality, so the standard approach
is used):

  1. SDXL renders a keyframe image from the text prompt.
  2. Stable Video Diffusion (img2vid-xt) animates that keyframe into a
     short video clip.

This mirrors how most self-hosted "text-to-video" products (Pika/Runway
alternatives built on open weights) are actually assembled, and keeps each
stage independently swappable/upgradable.
"""
import os
import uuid

from app.ai_engine.device import resolve_device
from app.ai_engine.model_registry import load_svd
from app.ai_engine.pipelines.image_generation import generate_image
from app.core.config import settings


def generate_video(prompt: str, duration_seconds: int, aspect_ratio: str) -> dict:
    import torch
    from diffusers.utils import export_to_video

    aspect_dims = {"16:9": (1024, 576), "9:16": (576, 1024), "1:1": (768, 768)}
    width, height = aspect_dims.get(aspect_ratio, (1024, 576))

    keyframe = generate_image(prompt, width=width, height=height, steps=25)

    from PIL import Image

    seed_image = Image.open(keyframe["file_path"]).convert("RGB")

    pipe = load_svd()
    generator = torch.Generator(device=resolve_device()).manual_seed(abs(hash(prompt)) % (2**32))
    fps = 7
    num_frames = min(max(int(duration_seconds * fps), fps), 25)  # SVD's practical frame ceiling

    frames = pipe(seed_image, num_frames=num_frames, generator=generator).frames[0]

    filename = f"svd_{uuid.uuid4().hex[:12]}.mp4"
    out_dir = os.path.join(settings.UPLOAD_DIR, "generated")
    os.makedirs(out_dir, exist_ok=True)
    file_path = os.path.join(out_dir, filename)
    export_to_video(frames, file_path, fps=fps)

    return {
        "video_url": f"/media/generated/{filename}",
        "thumbnail_url": keyframe["image_url"],
        "duration_seconds": round(num_frames / fps, 2),
        "aspect_ratio": aspect_ratio,
        "tokens_used": len(prompt.split()) * 3,
    }
