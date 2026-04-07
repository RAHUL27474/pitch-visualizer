

import asyncio
import hashlib
import io
import logging
import uuid
from pathlib import Path
from typing import Optional

import httpx
from PIL import Image

from app.config import (
    HUGGINGFACE_API_KEY,
    HF_IMAGE_MODEL,
    GENERATED_IMAGES_DIR,
)

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────────

MAX_RETRIES: int = 3
BASE_DELAY: float = 2.0          # doubles on each retry
RATE_LIMIT_DELAY: float = 1.0    # sleep before every API call (HF free tier: ~1 req/s)
REQUEST_TIMEOUT: float = 120.0   # image generation can take 30-60s on free tier
FALLBACK_IMAGE_URL: str = "https://placehold.co/768x512/1e1b4b/818cf8?text=Generation+Failed"

# Old api-inference.huggingface.co was sunset — use the new router endpoint
HF_API_BASE: str = "https://router.huggingface.co/hf-inference/models"

# ── In-memory prompt → path cache ─────────────────────────────────────

_cache: dict[str, str] = {}


class ImageGenerationError(Exception):
    """Raised when all image-generation attempts fail."""


def _ensure_output_dir() -> Path:
   
    GENERATED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    return GENERATED_IMAGES_DIR


def _cache_key(prompt: str) -> str:
    
    return hashlib.sha256(prompt.encode()).hexdigest()


async def _call_hf_api(prompt: str, api_key: str, model: str) -> Image.Image:
    
    url = f"{HF_API_BASE}/{model}"
    headers = {"Authorization": f"Bearer {api_key}"}
    payload = {"inputs": prompt}

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        resp = await client.post(url, headers=headers, json=payload)

        # HF returns 503 when a model is loading — include the message
        if resp.status_code == 503:
            body = resp.json()
            wait = body.get("estimated_time", 20)
            raise ImageGenerationError(
                f"Model is loading, estimated wait: {wait:.0f}s"
            )

        resp.raise_for_status()
        return Image.open(io.BytesIO(resp.content))


async def generate_image(prompt: str) -> str:
   
    key = _cache_key(prompt)
    if key in _cache:
        logger.info("Cache HIT for prompt (hash=%s…)", key[:12])
        return _cache[key]

    logger.info("Generating image — prompt: %.80s…", prompt)

    api_key = HUGGINGFACE_API_KEY
    if not api_key or api_key.startswith("your-"):
        raise ImageGenerationError(
            "HUGGINGFACE_API_KEY is not configured. "
            "Add it to your .env file."
        )

    output_dir = _ensure_output_dir()
    last_error: Exception = Exception("unknown")

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            # ── 2. Rate-limit pause ────────────────────────────────────
            await asyncio.sleep(RATE_LIMIT_DELAY)

            # ── 3. Call HF API ─────────────────────────────────────────
            image = await _call_hf_api(prompt, api_key, HF_IMAGE_MODEL)

            # ── 4. Save to disk ────────────────────────────────────────
            filename = f"{uuid.uuid4().hex}.png"
            filepath = output_dir / filename
            image.save(str(filepath), format="PNG")

            url_path = f"/static/generated/{filename}"
            logger.info("Image saved → %s (attempt %d)", url_path, attempt)

            # ── 5. Cache and return ────────────────────────────────────
            _cache[key] = url_path
            return url_path

        except ImageGenerationError:
            raise  # don't retry config errors
        except Exception as exc:
            last_error = exc
            delay = BASE_DELAY * (2 ** (attempt - 1))
            logger.warning(
                "HF attempt %d/%d failed: %s — retrying in %.0fs",
                attempt, MAX_RETRIES, exc, delay,
            )
            await asyncio.sleep(delay)

    raise ImageGenerationError(
        f"Image generation failed after {MAX_RETRIES} attempts. "
        f"Last error: {last_error}"
    )


async def create_image_from_prompt(prompt: str) -> str:
    try:
        return await generate_image(prompt)
    except ImageGenerationError as exc:
        logger.error("Returning fallback image: %s", exc)
        return FALLBACK_IMAGE_URL
