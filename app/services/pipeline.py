

import logging
from typing import Any

from app.services.text_segmentation import segment_text
from app.services.prompt_engineering import generate_prompt
from app.services.image_generator import create_image_from_prompt

logger = logging.getLogger(__name__)


async def _process_scene(
    index: int,
    scene: str,
    style: str,
) -> dict[str, Any]:
    """Build a single storyboard panel: enrich the prompt, then generate
    the image.  Returns a dict with scene text, prompt, and image path."""
    logger.info("Processing scene %d …", index + 1)

    prompt = await generate_prompt(scene, style)
    image_url = await create_image_from_prompt(prompt)

    return {
        "scene": scene,
        "prompt": prompt,
        "image_url": image_url,
    }


async def create_storyboard(
    text: str,
    style: str,
) -> list[dict[str, Any]]:
  
    scenes = segment_text(text)
    logger.info(
        "Pipeline started — %d scenes, style=%s", len(scenes), style,
    )

    results: list[dict[str, Any]] = []
    for i, scene in enumerate(scenes):
        panel = await _process_scene(i, scene, style)
        results.append(panel)

    logger.info("Pipeline complete — %d panels generated", len(results))
    return results
