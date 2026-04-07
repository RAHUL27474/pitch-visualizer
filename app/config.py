

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# ── API Keys ───────────────────────────────────────────────────────────

OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
HUGGINGFACE_API_KEY: str = os.getenv("HUGGINGFACE_API_KEY", "")

# ── Image generation settings ──────────────────────────────────────────

# SDXL works on HF's free inference tier via router.huggingface.co
HF_IMAGE_MODEL: str = os.getenv("HF_IMAGE_MODEL", "stabilityai/stable-diffusion-xl-base-1.0")

# Where generated images are saved on disk (served via /static)
GENERATED_IMAGES_DIR: Path = Path(__file__).resolve().parent / "static" / "generated"


def get_settings() -> dict:
    """Return a snapshot of all config values for debugging / health-checks."""
    return {
        "OPENAI_API_KEY": "***" if OPENAI_API_KEY else "(not set)",
        "HUGGINGFACE_API_KEY": "***" if HUGGINGFACE_API_KEY else "(not set)",
        "HF_IMAGE_MODEL": HF_IMAGE_MODEL,
        "GENERATED_IMAGES_DIR": str(GENERATED_IMAGES_DIR),
    }


def validate_hf_key() -> str:
    """Return the Hugging Face API key, raising if it is missing or placeholder."""
    if not HUGGINGFACE_API_KEY or HUGGINGFACE_API_KEY.startswith("your-"):
        raise RuntimeError(
            "HUGGINGFACE_API_KEY is not configured. "
            "Add it to your .env file:  HUGGINGFACE_API_KEY=hf_..."
        )
    return HUGGINGFACE_API_KEY
