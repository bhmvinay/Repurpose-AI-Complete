"""Text-to-Image via Stable Diffusion XL."""
import os
import uuid

from app.ai_engine.config import model_config
from app.ai_engine.device import resolve_device
from app.ai_engine.model_registry import load_sdxl
from app.core.config import settings


def generate_image(prompt: str, negative_prompt: str = "", width: int = 1024, height: int = 1024, steps: int = 30) -> dict:
    import torch

    pipe = load_sdxl()
    generator = torch.Generator(device=resolve_device()).manual_seed(abs(hash(prompt)) % (2**32))

    result = pipe(
        prompt=prompt,
        negative_prompt=negative_prompt or None,
        width=width,
        height=height,
        num_inference_steps=steps,
        generator=generator,
    )
    image = result.images[0]

    filename = f"sdxl_{uuid.uuid4().hex[:12]}.png"
    out_dir = os.path.join(settings.UPLOAD_DIR, "generated")
    os.makedirs(out_dir, exist_ok=True)
    file_path = os.path.join(out_dir, filename)
    image.save(file_path)

    return {
        "image_url": f"/media/generated/{filename}",
        "file_path": file_path,
        "width": width,
        "height": height,
        "tokens_used": len(prompt.split()) * 2,
    }
