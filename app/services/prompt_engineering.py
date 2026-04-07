

import logging
import os
import random
from typing import Optional

logger = logging.getLogger(__name__)

# ── Visual vocabulary used by the rule-based enricher ──────────────────

LIGHTING = [
    "soft golden-hour lighting",
    "dramatic side lighting with deep shadows",
    "cool blue ambient lighting",
    "warm overhead studio lighting",
    "moody neon-lit environment",
    "natural diffused daylight",
]

CAMERA_ANGLES = [
    "cinematic wide-angle shot",
    "close-up with shallow depth of field",
    "eye-level medium shot",
    "slightly low angle for dramatic effect",
    "bird's-eye overview",
    "over-the-shoulder perspective",
]

EMOTIONS = [
    "conveying determination and focus",
    "with a sense of urgency",
    "expressing relief and satisfaction",
    "showing curiosity and wonder",
    "radiating confidence",
    "evoking tension and anticipation",
]

STYLE_MAP = {
    "photorealistic": "photorealistic, ultra-detailed, 8K resolution, shot on Canon EOS R5",
    "digital_art": "digital art, highly detailed illustration, vibrant colours, trending on ArtStation",
    "cartoon": "cartoon style, bold outlines, bright flat colours, Pixar-inspired 3D render",
}


def _rule_based_prompt(scene: str, style: str) -> str:
    """Enrich *scene* with deterministic visual cues drawn from curated
    vocabulary lists.  Gives solid results without any API call."""
    lighting = random.choice(LIGHTING)
    angle = random.choice(CAMERA_ANGLES)
    emotion = random.choice(EMOTIONS)
    style_tag = STYLE_MAP.get(style, STYLE_MAP["digital_art"])

    return (
        f"{scene.rstrip('.')}. "
        f"{angle}, {lighting}, {emotion}. "
        f"{style_tag}."
    )


async def _llm_refined_prompt(scene: str, style: str, api_key: str) -> str:
    """Use OpenAI GPT to produce a more creative image-generation prompt."""
    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=api_key)
        style_label = style.replace("_", " ").title()

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            max_tokens=200,
            temperature=0.7,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert at writing image-generation prompts. "
                        "Given a scene description and a visual style, produce a single, "
                        "vivid prompt suitable for DALL·E or Stable Diffusion. "
                        "Include visual details, lighting, camera angle, emotion, and environment. "
                        "Do NOT include any explanation — return only the prompt text."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Scene: {scene}\nStyle: {style_label}",
                },
            ],
        )
        prompt = response.choices[0].message.content.strip()
        logger.info("LLM-refined prompt generated (%d chars)", len(prompt))
        return prompt

    except Exception as exc:
        logger.warning("LLM refinement failed (%s), falling back to rule-based", exc)
        return _rule_based_prompt(scene, style)


async def generate_prompt(
    scene: str,
    style: str,
    use_llm: bool = True,
    api_key: Optional[str] = None,
) -> str:
    """Return an enhanced image-generation prompt for *scene*.

    Attempts LLM refinement first (if *use_llm* is True and an API key
    is available).  Falls back to the deterministic rule-based enricher
    automatically.
    """
    key = api_key or os.getenv("OPENAI_API_KEY", "")

    if use_llm and key and not key.startswith("your-"):
        return await _llm_refined_prompt(scene, style, key)

    return _rule_based_prompt(scene, style)
