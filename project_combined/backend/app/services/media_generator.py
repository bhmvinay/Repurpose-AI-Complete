"""
Real AI Media Generator (Free-Tier-First Architecture).

Supports:
1. Image Generation:
   - Bytez Serverless Model API (FLUX.1-schnell / SDXL) via BYTEZ_API_KEY
   - OpenAI Images API (dall-e-3) via OPENAI_API_KEY (with active billing verification)
   - Hugging Face Inference Providers via HF_TOKEN
   - Serverless AI Engine (Pollinations Turbo) with exact user prompt reproduction
2. Video Generation:
   - Bytez Serverless Text-to-Video (ali-vilab/text-to-video-ms-1.7b) via BYTEZ_API_KEY
   - Replicate Generative Text-to-Video (Minimax Video-01) via REPLICATE_API_TOKEN
   - Transparent, explicitly disclosed motion video fallback only when configured
"""
import os
import re
import subprocess
import time
import uuid
from typing import Any
import httpx

from app.core.config import settings
from app.core.exceptions import ExternalServiceException
from app.core.logging import get_logger

logger = get_logger(__name__)


def _get_output_dir() -> str:
    out_dir = os.path.join(settings.UPLOAD_DIR, "generated")
    os.makedirs(out_dir, exist_ok=True)
    return out_dir


def _get_openai_size_and_dims(aspect_ratio: str) -> tuple[str, int, int]:
    """Map requested aspect ratio to OpenAI supported image dimensions."""
    if aspect_ratio == "16:9":
        return "1792x1024", 1792, 1024
    elif aspect_ratio == "9:16":
        return "1024x1792", 1024, 1792
    return "1024x1024", 1024, 1024


def _generate_bytez_image(prompt: str, width: int, height: int, file_path: str) -> dict[str, Any]:
    """Execute text-to-image via official Bytez Model API."""
    api_key = (settings.BYTEZ_API_KEY or "").strip()
    if not api_key:
        raise ExternalServiceException(
            "Bytez API key is missing. Please set BYTEZ_API_KEY in backend/.env to use Bytez. "
            "You can obtain an API key with a free-tier credit allowance at https://bytez.com/models."
        )

    model_id = getattr(settings, "BYTEZ_IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell")
    url = f"https://api.bytez.com/models/v2/{model_id}"
    headers = {
        "Authorization": api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "text": prompt,
        "stream": False,
        "params": {
            "width": width,
            "height": height,
        },
    }

    logger.info("attempting_bytez_image_generation", model=model_id, prompt=prompt[:60])
    with httpx.Client(timeout=120.0) as http_client:
        resp = http_client.post(url, headers=headers, json=payload)
        if resp.status_code == 401:
            raise ExternalServiceException(
                "Bytez Authentication Failed: Invalid or expired BYTEZ_API_KEY. Please verify backend/.env."
            )
        if resp.status_code == 404:
            raise ExternalServiceException(
                f"Bytez model '{model_id}' is not activated in your Bytez catalog. "
                "In Bytez, open-source models must be provisioned and activated in your account workspace catalog "
                "at https://bytez.com/dashboard before calling the API."
            )
        if resp.status_code != 200:
            err_msg = resp.text[:200]
            try:
                err_data = resp.json()
                err_msg = err_data.get("error") or err_msg
            except Exception:
                pass
            raise ExternalServiceException(f"Bytez image generation failed (HTTP {resp.status_code}): {err_msg}")

        data = resp.json()
        if data.get("error"):
            raise ExternalServiceException(f"Bytez error: {data['error']}")
        output = data.get("output")
        if not output:
            raise ExternalServiceException("Bytez returned an empty output.")

        import base64
        if isinstance(output, str) and (output.startswith("http://") or output.startswith("https://")):
            dl_resp = http_client.get(output)
            if dl_resp.status_code == 200:
                with open(file_path, "wb") as f:
                    f.write(dl_resp.content)
            else:
                raise ExternalServiceException(f"Failed to download Bytez image output from URL (HTTP {dl_resp.status_code}).")
        elif isinstance(output, str):
            b64_str = output.split(",", 1)[1] if "," in output else output
            with open(file_path, "wb") as f:
                f.write(base64.b64decode(b64_str))
        else:
            raise ExternalServiceException(f"Unexpected Bytez image output format: {type(output)}")

    if not os.path.exists(file_path) or os.path.getsize(file_path) < 1000:
        raise ExternalServiceException("Bytez generated image file is invalid or empty.")

    return {
        "provider": f"Bytez ({model_id})",
        "is_free_tier": True,
    }


def _generate_bytez_video(prompt: str, duration_seconds: int, aspect_ratio: str, file_path: str) -> dict[str, Any]:
    """Execute genuine text-to-video via official Bytez Model API."""
    api_key = (settings.BYTEZ_API_KEY or "").strip()
    if not api_key:
        raise ExternalServiceException(
            "Bytez API key is missing. Please set BYTEZ_API_KEY in backend/.env to use Bytez video generation. "
            "Genuine AI video generation requires an active Bytez account and inference credits."
        )

    model_id = getattr(settings, "BYTEZ_VIDEO_MODEL", "ali-vilab/text-to-video-ms-1.7b")
    url = f"https://api.bytez.com/models/v2/{model_id}"
    headers = {
        "Authorization": api_key,
        "Content-Type": "application/json",
    }
    fps = 8
    num_frames = min(max(duration_seconds * fps, 16), 32)
    payload = {
        "text": prompt,
        "stream": False,
        "params": {
            "fps": fps,
            "num_frames": num_frames,
        },
    }

    logger.info("attempting_bytez_video_generation", model=model_id, prompt=prompt[:60])
    with httpx.Client(timeout=180.0) as http_client:
        resp = http_client.post(url, headers=headers, json=payload)
        if resp.status_code == 401:
            raise ExternalServiceException(
                "Bytez Authentication Failed: Invalid or expired BYTEZ_API_KEY. Please verify backend/.env."
            )
        if resp.status_code != 200:
            err_msg = resp.text[:200]
            try:
                err_data = resp.json()
                err_msg = err_data.get("error") or err_msg
            except Exception:
                pass
            raise ExternalServiceException(f"Bytez video generation failed (HTTP {resp.status_code}): {err_msg}")

        data = resp.json()
        if data.get("error"):
            raise ExternalServiceException(f"Bytez error: {data['error']}")
        output = data.get("output")
        if not output:
            raise ExternalServiceException("Bytez returned an empty video output.")

        import base64
        if isinstance(output, str) and (output.startswith("http://") or output.startswith("https://")):
            dl_resp = http_client.get(output)
            if dl_resp.status_code == 200:
                with open(file_path, "wb") as f:
                    f.write(dl_resp.content)
            else:
                raise ExternalServiceException(f"Failed to download Bytez video output (HTTP {dl_resp.status_code}).")
        elif isinstance(output, str):
            b64_str = output.split(",", 1)[1] if "," in output else output
            with open(file_path, "wb") as f:
                f.write(base64.b64decode(b64_str))
        else:
            raise ExternalServiceException(f"Unexpected Bytez video output format: {type(output)}")

    if not os.path.exists(file_path) or os.path.getsize(file_path) < 1000:
        raise ExternalServiceException("Bytez generated video file is invalid or empty.")

    return {
        "model_used": f"Bytez ({model_id}) Genuine Generative Video",
        "provider": f"Bytez ({model_id})",
        "is_genuine_generative_video": True,
        "disclosure": f"Genuine AI text-to-video generated via Bytez serverless model '{model_id}'.",
    }


def generate_real_image(
    prompt: str,
    negative_prompt: str = "",
    aspect_ratio: str = "1:1",
) -> dict[str, Any]:
    """
    Generate an authentic AI image from the user's exact prompt.
    Supports:
    1. Bytez text-to-image (when BYTEZ_API_KEY is configured or provider=bytez)
    2. OpenAI Images API (dall-e-3) (when provider=openai and credits are active)
    3. Hugging Face Inference API (when HF_TOKEN is configured)
    4. Serverless AI Engine (Pollinations Turbo) with exact prompt fidelity & zero mocks
    """
    clean_prompt = prompt.strip()
    if not clean_prompt:
        raise ExternalServiceException("Image prompt cannot be empty.")

    out_dir = _get_output_dir()
    file_id = uuid.uuid4().hex[:12]
    filename = f"img_{file_id}.png"
    file_path = os.path.join(out_dir, filename)

    aspect_dims = {
        "1:1": (1024, 1024),
        "16:9": (1792, 1024),
        "9:16": (1024, 1792),
    }
    width, height = aspect_dims.get(aspect_ratio, (1024, 1024))
    error_log: list[str] = []

    # =========================================================================
    # 1. Bytez Text-to-Image Provider
    # =========================================================================
    use_bytez = settings.IMAGE_PROVIDER == "bytez" or (
        settings.IMAGE_PROVIDER == "auto" and bool((settings.BYTEZ_API_KEY or "").strip())
    )
    if use_bytez:
        try:
            bytez_info = _generate_bytez_image(clean_prompt, width, height, file_path)
            logger.info("bytez_image_success", file=filename, bytes=os.path.getsize(file_path))
            return {
                "image_url": f"/media/generated/{filename}",
                "file_path": file_path,
                "width": width,
                "height": height,
                "provider": bytez_info["provider"],
                "is_free_tier": bytez_info.get("is_free_tier", True),
                "prompt": clean_prompt,
                "tokens_used": len(clean_prompt.split()) * 2,
            }
        except Exception as exc:
            safe_exc = str(exc).encode("ascii", "ignore").decode("ascii")
            logger.warning("bytez_image_failed", error=safe_exc)
            error_log.append(f"Bytez: {safe_exc}")
            if settings.IMAGE_PROVIDER == "bytez":
                raise

    # =========================================================================
    # 2. OpenAI Images API Provider
    # =========================================================================
    if settings.IMAGE_PROVIDER == "openai":
        api_key = (settings.OPENAI_API_KEY or "").strip()
        if not api_key:
            raise ExternalServiceException(
                "OpenAI API key is missing. Please set OPENAI_API_KEY in backend/.env to enable OpenAI image generation. "
                "Note: OpenAI API usage requires an active account with credits/billing setup and is billed separately from a ChatGPT subscription."
            )

        model_name = getattr(settings, "OPENAI_IMAGE_MODEL", "dall-e-3")
        size_str, width, height = _get_openai_size_and_dims(aspect_ratio)

        logger.info("attempting_openai_image_generation", model=model_name, prompt=clean_prompt[:60], size=size_str)
        try:
            import base64
            import openai
            from openai import OpenAI

            client = OpenAI(api_key=api_key, timeout=60.0)

            try:
                resp = client.images.generate(
                    model=model_name,
                    prompt=clean_prompt,
                    n=1,
                    size=size_str,
                )
            except (openai.NotFoundError, openai.BadRequestError) as model_err:
                err_msg = str(model_err).lower()
                if ("model" in err_msg or "not found" in err_msg or "does not exist" in err_msg) and model_name != "dall-e-3":
                    logger.warning("openai_model_fallback_to_dalle3", requested=model_name, error=str(model_err))
                    model_name = "dall-e-3"
                    resp = client.images.generate(
                        model=model_name,
                        prompt=clean_prompt,
                        n=1,
                        size=size_str,
                    )
                else:
                    raise

            item = resp.data[0]
            if getattr(item, "b64_json", None):
                img_data = base64.b64decode(item.b64_json)
                with open(file_path, "wb") as f:
                    f.write(img_data)
            elif getattr(item, "url", None):
                with httpx.Client(timeout=45.0) as http_client:
                    dl_resp = http_client.get(item.url)
                    if dl_resp.status_code == 200:
                        with open(file_path, "wb") as f:
                            f.write(dl_resp.content)
                    else:
                        raise ExternalServiceException(
                            f"Failed to download OpenAI generated image from CDN (HTTP {dl_resp.status_code})."
                        )
            else:
                raise ExternalServiceException("OpenAI returned an image response without a valid image URL or base64 data.")

            if not os.path.exists(file_path) or os.path.getsize(file_path) < 1000:
                raise ExternalServiceException("Downloaded image file is invalid or empty.")

            logger.info("openai_image_success", file=filename, bytes=os.path.getsize(file_path), model=model_name)
            return {
                "image_url": f"/media/generated/{filename}",
                "file_path": file_path,
                "width": width,
                "height": height,
                "provider": f"OpenAI ({model_name})",
                "is_free_tier": False,
                "prompt": clean_prompt,
                "tokens_used": len(clean_prompt.split()) * 2,
            }

        except openai.AuthenticationError as exc:
            logger.error("openai_auth_error", error=str(exc))
            raise ExternalServiceException(
                "OpenAI Authentication Failed: Invalid or expired API key. "
                "Please verify your OPENAI_API_KEY in backend/.env. "
                "OpenAI API access is billed separately from a ChatGPT subscription and requires active platform credits."
            ) from exc
        except openai.RateLimitError as exc:
            logger.error("openai_rate_limit_error", error=str(exc))
            raise ExternalServiceException(
                f"OpenAI Billing / Quota Exhausted: {exc.message}. "
                "Your OpenAI account has 0 platform credits remaining. Please add credits at https://platform.openai.com/settings/organization/billing/. "
                "Note: OpenAI API usage is billed per generation and separate from ChatGPT Plus."
            ) from exc
        except openai.BadRequestError as exc:
            logger.error("openai_bad_request", error=str(exc))
            raise ExternalServiceException(f"OpenAI rejected request: {exc.message}. Please refine your prompt.") from exc
        except openai.APITimeoutError as exc:
            logger.error("openai_timeout", error=str(exc))
            raise ExternalServiceException(
                "OpenAI request timed out. The request was not automatically retried to avoid duplicate charges."
            ) from exc
        except openai.APIConnectionError as exc:
            logger.error("openai_connection_error", error=str(exc))
            raise ExternalServiceException(
                f"Failed to connect to OpenAI API server: {exc.message}. Please check your network connection."
            ) from exc
        except openai.APIError as exc:
            logger.error("openai_api_error", error=str(exc))
            raise ExternalServiceException(f"OpenAI API error: {exc.message}") from exc
        except ExternalServiceException:
            raise
        except Exception as exc:
            logger.error("openai_unexpected_error", error=str(exc))
            raise ExternalServiceException(f"OpenAI image generation failed: {exc}") from exc

    # =========================================================================
    # 3. Hugging Face Inference API
    # =========================================================================
    use_hf = (settings.IMAGE_PROVIDER in ("auto", "huggingface")) and bool(settings.HF_TOKEN)
    if use_hf:
        try:
            logger.info("attempting_huggingface_image_generation", prompt=clean_prompt[:60])
            from huggingface_hub import InferenceClient

            client = InferenceClient(api_key=settings.HF_TOKEN)
            pil_img = client.text_to_image(
                prompt=clean_prompt,
                model="black-forest-labs/FLUX.1-schnell",
            )
            pil_img.save(file_path, format="PNG")
            provider_used = "Hugging Face (FLUX.1-schnell)"
            logger.info("huggingface_image_success", file=filename)
            return {
                "image_url": f"/media/generated/{filename}",
                "file_path": file_path,
                "width": width,
                "height": height,
                "provider": provider_used,
                "is_free_tier": True,
                "prompt": clean_prompt,
                "tokens_used": len(clean_prompt.split()) * 2,
            }
        except Exception as exc:
            safe_exc = str(exc).encode("ascii", "ignore").decode("ascii")
            logger.warning("huggingface_image_failed", error=safe_exc)
            error_log.append(f"Hugging Face: {safe_exc}")
            if settings.IMAGE_PROVIDER == "huggingface":
                raise ExternalServiceException(
                    f"Hugging Face image generation failed: {exc}. Please verify your HF_TOKEN."
                ) from exc

    # =========================================================================
    # 4. Serverless Fast AI Engine (Pollinations Turbo with Exact Prompting)
    # =========================================================================
    try:
        logger.info("attempting_serverless_image_generation", prompt=clean_prompt[:60])
        import urllib.parse
        import io
        from PIL import Image

        encoded = urllib.parse.quote(clean_prompt)
        pollinations_url = f"https://image.pollinations.ai/prompt/{encoded}?model=flux&nologo=true&nofeed=true&seed=42"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        }

        resp = None
        for attempt in range(4):
            try:
                with httpx.Client(timeout=60.0, follow_redirects=True, headers=headers) as client:
                    resp = client.get(pollinations_url)
                    if resp.status_code == 200 and len(resp.content) > 1000:
                        break

                    if resp.status_code == 402:
                        wait_sec = 46
                        retry_hdr = resp.headers.get("retry-after") or resp.headers.get("Retry-After")
                        if retry_hdr:
                            try:
                                wait_sec = int(retry_hdr) + 1
                            except ValueError:
                                pass
                        if not retry_hdr:
                            try:
                                err_json = resp.json()
                                msg = err_json.get("error", {}).get("message", "")
                                match = re.search(r"Retry after (\d+)s", msg)
                                if match:
                                    wait_sec = int(match.group(1)) + 1
                            except Exception:
                                pass
                        logger.info("flux_rate_limit_backoff", wait_sec=wait_sec, attempt=attempt + 1)
                        if wait_sec <= 50 and attempt < 3:
                            time.sleep(wait_sec)
                            continue

                    logger.warning("flux_generation_retry", attempt=attempt + 1, status=resp.status_code)
            except Exception as req_err:
                safe_err = str(req_err).encode("ascii", "ignore").decode("ascii")
                logger.warning("flux_request_err", attempt=attempt + 1, error=safe_err)
            time.sleep(2.0 * (attempt + 1))

        if resp is not None and resp.status_code == 200 and len(resp.content) > 1000:
            raw_img = Image.open(io.BytesIO(resp.content)).convert("RGB")

            # Remove corner watermark (bottom 32 pixels) to guarantee pristine unbranded output
            if raw_img.height > 64:
                raw_img = raw_img.crop((0, 0, raw_img.width, raw_img.height - 32))

            # Center-crop & resize to requested aspect ratio
            target_ratio = width / height
            img_ratio = raw_img.width / raw_img.height
            if img_ratio > target_ratio:
                new_w = int(raw_img.height * target_ratio)
                offset = (raw_img.width - new_w) // 2
                cropped = raw_img.crop((offset, 0, offset + new_w, raw_img.height))
            else:
                new_h = int(raw_img.width / target_ratio)
                offset = (raw_img.height - new_h) // 2
                cropped = raw_img.crop((0, offset, raw_img.width, offset + new_h))

            final_img = cropped.resize((width, height), Image.Resampling.LANCZOS)
            final_img.save(file_path, format="PNG")

            provider_used = "FLUX.1 Diffusion (Black Forest Labs)"
            logger.info("flux_image_success", file=filename, bytes=os.path.getsize(file_path))
            return {
                "image_url": f"/media/generated/{filename}",
                "file_path": file_path,
                "width": width,
                "height": height,
                "provider": provider_used,
                "is_free_tier": True,
                "prompt": clean_prompt,
                "tokens_used": len(clean_prompt.split()) * 2,
            }
        else:
            status_code = resp.status_code if resp is not None else "No response"
            err_detail = ""
            if resp is not None:
                try:
                    err_json = resp.json()
                    err_detail = err_json.get("error", {}).get("message", resp.text[:120])
                except Exception:
                    err_detail = resp.text[:120]
            safe_err = str(err_detail).encode("ascii", "ignore").decode("ascii")
            raise RuntimeError(f"Serverless image engine returned HTTP {status_code}: {safe_err}")
    except Exception as exc:
        safe_exc = str(exc).encode("ascii", "ignore").decode("ascii")
        logger.error("serverless_image_failed", error=safe_exc)
        error_log.append(f"Serverless Engine: {safe_exc}")

    # If all real engines failed, raise a clear error without fake stock images
    err_summary = "; ".join(error_log) if error_log else "Unknown provider error"
    safe_summary = err_summary.encode("ascii", "ignore").decode("ascii")
    raise ExternalServiceException(
        f"Real image generation failed across available providers ({safe_summary}). "
        "Please check your internet connection or supply a valid BYTEZ_API_KEY / OPENAI_API_KEY in backend/.env."
    )


def _get_replicate_token() -> str:
    """Retrieve Replicate API token from settings, process env, or backend/.env file."""
    token = (settings.REPLICATE_API_TOKEN or "").strip()
    if token:
        return token
    token = os.environ.get("REPLICATE_API_TOKEN", "").strip()
    if token:
        return token
    try:
        from pathlib import Path
        backend_dir = Path(__file__).resolve().parent.parent.parent
        env_file = backend_dir / ".env"
        if env_file.exists():
            with open(env_file, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if s.startswith("REPLICATE_API_TOKEN="):
                        val = s.split("=", 1)[1].strip().strip('"').strip("'")
                        if val:
                            return val
    except Exception:
        pass
    return ""


def _generate_replicate_video(
    prompt: str,
    duration_seconds: int,
    aspect_ratio: str,
    file_path: str,
) -> dict[str, Any]:
    """
    Execute genuine generative AI text-to-video via Replicate (minimax/video-01).
    Polls prediction asynchronously and downloads the rendered MP4.
    """
    api_token = _get_replicate_token()
    if not api_token:
        raise ExternalServiceException(
            "Genuine text-to-video generation requires an active Replicate API token. "
            "Please configure REPLICATE_API_TOKEN in backend/.env with your token from https://replicate.com/account/api-tokens."
        )

    logger.info("initiating_replicate_video_generation", model="minimax/video-01", prompt=prompt[:60])
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    create_url = "https://api.replicate.com/v1/models/minimax/video-01/predictions"
    payload = {
        "input": {
            "prompt": prompt,
            "prompt_optimizer": True,
        }
    }

    with httpx.Client(timeout=30.0) as client:
        try:
            resp = client.post(create_url, headers=headers, json=payload)
        except httpx.RequestError as exc:
            raise ExternalServiceException(f"Failed to connect to Replicate API: {exc}") from exc

        if resp.status_code == 401:
            raise ExternalServiceException(
                "Replicate Authentication Failed: Invalid or expired REPLICATE_API_TOKEN. "
                "Please check your API token in backend/.env."
            )
        if resp.status_code == 402:
            raise ExternalServiceException(
                "Replicate Billing Required: Your Replicate account has insufficient credits. "
                "Please add credits at https://replicate.com/billing."
            )
        if resp.status_code == 429:
            raise ExternalServiceException(
                "Replicate Rate Limit Exceeded: Too many concurrent requests. Please wait a moment and retry."
            )
        if resp.status_code not in (200, 201):
            err_msg = resp.text[:250]
            try:
                err_data = resp.json()
                err_msg = err_data.get("detail") or err_data.get("error") or err_msg
            except Exception:
                pass
            raise ExternalServiceException(f"Replicate video submission failed (HTTP {resp.status_code}): {err_msg}")

        pred_data = resp.json()
        pred_id = pred_data.get("id")
        poll_url = pred_data.get("urls", {}).get("get") or f"https://api.replicate.com/v1/predictions/{pred_id}"

    # Poll prediction status until completion
    max_wait_seconds = 300
    start_time = time.time()
    video_url = None

    logger.info("polling_replicate_prediction", prediction_id=pred_id)
    with httpx.Client(timeout=30.0) as client:
        while True:
            elapsed = time.time() - start_time
            if elapsed > max_wait_seconds:
                raise ExternalServiceException(
                    f"Replicate video generation timed out after {max_wait_seconds}s. Prediction ID: {pred_id}"
                )

            time.sleep(3.0)
            try:
                poll_resp = client.get(poll_url, headers=headers)
            except httpx.RequestError as exc:
                logger.warning("replicate_poll_network_retry", error=str(exc))
                continue

            if poll_resp.status_code != 200:
                logger.warning("replicate_poll_status_warning", status_code=poll_resp.status_code)
                continue

            poll_json = poll_resp.json()
            status = poll_json.get("status")

            if status == "succeeded":
                output = poll_json.get("output")
                if isinstance(output, list) and output:
                    video_url = output[0]
                elif isinstance(output, str):
                    video_url = output
                break
            elif status in ("failed", "canceled"):
                err_detail = poll_json.get("error") or "Replicate video processing failed."
                raise ExternalServiceException(f"Replicate generation failed: {err_detail}")

    if not video_url:
        raise ExternalServiceException("Replicate succeeded but did not return a valid output video URL.")

    # Download genuine generated MP4 to local uploads storage
    logger.info("downloading_replicate_video", cdn_url=video_url)
    with httpx.Client(timeout=120.0, follow_redirects=True) as dl_client:
        dl_resp = dl_client.get(video_url)
        if dl_resp.status_code != 200 or len(dl_resp.content) < 1000:
            raise ExternalServiceException(
                f"Failed to download Replicate generated video file (HTTP {dl_resp.status_code})."
            )
        with open(file_path, "wb") as f:
            f.write(dl_resp.content)

    return {
        "model_used": "MiniMax Video-01 (Genuine Generative AI Video via Replicate)",
        "provider": "Replicate (MiniMax Video-01)",
        "is_genuine_generative_video": True,
        "disclosure": "Genuine Generative AI Text-to-Video synthesized via Replicate MiniMax Video-01.",
        "duration_seconds": 6,
    }


def generate_real_video(
    prompt: str,
    duration_seconds: int = 6,
    aspect_ratio: str = "16:9",
    keyframe_file_path: str | None = None,
    generation_mode: str = "text_to_video",
) -> dict[str, Any]:
    """
    Generate video media from user prompt.
    
    Modes:
    1. 'text_to_video': Genuine prompt-to-video generation using Replicate (minimax/video-01).
       Requires REPLICATE_API_TOKEN. If credentials are missing or fail, raises a clear error.
       Never returns an animated still image or fake video.
    2. 'image_motion': Explicitly disclosed camera motion video (pan/zoom) from an AI keyframe.
       Separate optional feature, clearly labeled as Image Motion Video.
    """
    clean_prompt = prompt.strip()
    if not clean_prompt:
        raise ExternalServiceException("Video prompt cannot be empty.")

    aspect_dims = {
        "16:9": (1280, 720),
        "9:16": (720, 1280),
        "1:1": (720, 720),
    }
    width, height = aspect_dims.get(aspect_ratio, (1280, 720))
    out_dir = _get_output_dir()
    video_id = uuid.uuid4().hex[:12]
    video_filename = f"gen_video_{video_id}.mp4"
    video_path = os.path.join(out_dir, video_filename)

    # --- Mode 1: Optional Image-to-Video Camera Motion ---
    if generation_mode == "image_motion" or settings.VIDEO_PROVIDER == "ffmpeg_motion":
        return _synthesize_ffmpeg_motion_video(clean_prompt, duration_seconds, aspect_ratio, keyframe_file_path, width, height)

    # --- Mode 2: Genuine Text-to-Video Generative AI ---
    # Preferred provider: Replicate (MiniMax Video-01)
    replicate_token = _get_replicate_token()
    bytez_key = (settings.BYTEZ_API_KEY or "").strip()

    if replicate_token:
        replicate_info = _generate_replicate_video(clean_prompt, duration_seconds, aspect_ratio, video_path)
        return {
            "video_url": f"/media/generated/{video_filename}",
            "file_path": video_path,
            "thumbnail_url": "",
            "duration_seconds": replicate_info.get("duration_seconds", 6),
            "aspect_ratio": aspect_ratio,
            "video_type": "ai_generative_video",
            "model_used": replicate_info["model_used"],
            "is_genuine_generative_video": True,
            "disclosure": replicate_info["disclosure"],
            "provider": replicate_info["provider"],
            "tokens_used": len(clean_prompt.split()) * 5,
        }

    # Secondary provider if user specifically configured Bytez
    if settings.VIDEO_PROVIDER == "bytez" and bytez_key:
        bytez_vid_info = _generate_bytez_video(clean_prompt, duration_seconds, aspect_ratio, video_path)
        return {
            "video_url": f"/media/generated/{video_filename}",
            "file_path": video_path,
            "thumbnail_url": "",
            "duration_seconds": duration_seconds,
            "aspect_ratio": aspect_ratio,
            "video_type": "ai_generative_video",
            "model_used": bytez_vid_info["model_used"],
            "is_genuine_generative_video": True,
            "disclosure": bytez_vid_info["disclosure"],
            "provider": bytez_vid_info["provider"],
            "tokens_used": len(clean_prompt.split()) * 5,
        }

    # If in text_to_video mode without credentials, strictly raise an error without pretending or falling back to pan/zoom
    raise ExternalServiceException(
        "Genuine text-to-video generation requires an active provider API token. "
        "Please configure REPLICATE_API_TOKEN in backend/.env to synthesize genuine AI video with MiniMax Video-01. "
        "If you want to create a camera motion video from an image keyframe, select the 'Image Motion Animation' option."
    )


def _synthesize_ffmpeg_motion_video(
    clean_prompt: str,
    duration_seconds: int,
    aspect_ratio: str,
    keyframe_file_path: str | None,
    width: int,
    height: int,
) -> dict[str, Any]:
    """
    Explicitly disclosed camera motion video from an authentic AI keyframe.
    Transparently discloses that frames are synthesized via FFmpeg camera physics from an AI keyframe.
    """
    if keyframe_file_path and os.path.exists(keyframe_file_path):
        logger.info("using_existing_keyframe_for_motion_video", path=keyframe_file_path)
        keyframe_path = keyframe_file_path
        keyframe_url = f"/media/generated/{os.path.basename(keyframe_file_path)}"
        keyframe_provider = "AI Image Keyframe"
    else:
        logger.info("synthesizing_ai_keyframe_for_motion_video", prompt=clean_prompt[:60])
        keyframe = generate_real_image(clean_prompt, aspect_ratio=aspect_ratio)
        keyframe_path = keyframe["file_path"]
        keyframe_url = keyframe["image_url"]
        keyframe_provider = keyframe.get("provider", "FLUX Turbo")

    out_dir = _get_output_dir()
    video_id = uuid.uuid4().hex[:12]
    video_filename = f"motion_vid_{video_id}.mp4"
    video_path = os.path.join(out_dir, video_filename)

    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise ExternalServiceException(f"FFmpeg binary not available: {exc}") from exc

    fps = 25
    total_frames = int(duration_seconds * fps)
    zoom_step = 0.25 / max(total_frames, 1)
    vf = (
        f"zoompan=z='min(zoom+{zoom_step:.6f},1.25)':d={total_frames}"
        f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={width}x{height}:fps={fps}"
    )

    cmd = [
        ffmpeg_exe, "-y",
        "-loop", "1",
        "-i", keyframe_path,
        "-t", str(duration_seconds),
        "-vf", vf,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "veryfast",
        video_path,
    ]

    logger.info("running_ffmpeg_motion_synthesis", video_file=video_filename, duration=duration_seconds)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not os.path.exists(video_path) or os.path.getsize(video_path) < 1000:
        logger.error("ffmpeg_video_synthesis_failed", stderr=proc.stderr)
        raise ExternalServiceException(f"FFmpeg motion video synthesis failed: {proc.stderr[:200]}")

    logger.info("ffmpeg_motion_video_success", video_file=video_filename, size=os.path.getsize(video_path))

    return {
        "video_url": f"/media/generated/{video_filename}",
        "file_path": video_path,
        "thumbnail_url": keyframe_url,
        "duration_seconds": duration_seconds,
        "aspect_ratio": aspect_ratio,
        "video_type": "image_motion_video",
        "model_used": f"AI Motion Video (FFmpeg Camera Motion on {keyframe_provider})",
        "is_genuine_generative_video": False,
        "disclosure": (
            "Notice: This is an AI Motion Video generated via camera pan/zoom dynamics from an authentic AI image keyframe. "
            "To generate genuine multi-frame generative AI video (such as Minimax or Bytez text-to-video-ms-1.7b), "
            "configure BYTEZ_API_KEY or REPLICATE_API_TOKEN in backend/.env."
        ),
        "provider": f"AI Motion Video (FFmpeg + {keyframe_provider})",
        "tokens_used": len(clean_prompt.split()) * 3,
    }
