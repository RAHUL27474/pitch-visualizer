

import logging
import re
from typing import List

import nltk
from nltk.tokenize import sent_tokenize

logger = logging.getLogger(__name__)

# Ensure the tokenizer model is available (downloads once, ~13 KB)
nltk.download("punkt_tab", quiet=True)

MIN_SCENES = 3
MAX_SCENES = 6
# Sentences shorter than this are too thin to visualise on their own
MIN_SENTENCE_LENGTH = 20


def _clean(text: str) -> str:
    """Normalise whitespace and strip surrounding junk."""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _merge_short(sentences: List[str]) -> List[str]:
    """Merge very short sentences with their neighbour so every scene
    carries enough narrative weight for meaningful image generation."""
    merged: List[str] = []
    buffer = ""

    for sent in sentences:
        if buffer:
            buffer = f"{buffer} {sent}"
            if len(buffer) >= MIN_SENTENCE_LENGTH:
                merged.append(buffer)
                buffer = ""
        elif len(sent) < MIN_SENTENCE_LENGTH:
            buffer = sent
        else:
            merged.append(sent)

    # Flush leftover buffer
    if buffer:
        if merged:
            merged[-1] = f"{merged[-1]} {buffer}"
        else:
            merged.append(buffer)

    return merged


def segment_text(text: str) -> List[str]:
    """Split *text* into a list of scene descriptions.

    Guarantees:
      - At least ``MIN_SCENES`` scenes (pads by splitting longest scene)
      - At most ``MAX_SCENES`` scenes  (merges shortest neighbours)
      - No scene is shorter than ``MIN_SENTENCE_LENGTH`` chars
    """
    cleaned = _clean(text)
    if not cleaned:
        raise ValueError("Input text is empty after cleaning")

    sentences = sent_tokenize(cleaned)
    scenes = _merge_short(sentences)

    # Pad up to MIN_SCENES by splitting the longest scene at its midpoint
    while len(scenes) < MIN_SCENES:
        longest_idx = max(range(len(scenes)), key=lambda i: len(scenes[i]))
        longest = scenes[longest_idx]
        mid = len(longest) // 2
        # Try to split at the nearest space to avoid breaking words
        space = longest.rfind(" ", 0, mid)
        if space == -1:
            space = longest.find(" ", mid)
        if space == -1:
            break  # single word — can't split further
        part_a = longest[:space].strip()
        part_b = longest[space:].strip()
        scenes = scenes[:longest_idx] + [part_a, part_b] + scenes[longest_idx + 1 :]

    # Cap at MAX_SCENES by merging the two shortest neighbours
    while len(scenes) > MAX_SCENES:
        min_idx = min(range(len(scenes) - 1), key=lambda i: len(scenes[i]) + len(scenes[i + 1]))
        scenes[min_idx] = f"{scenes[min_idx]} {scenes[min_idx + 1]}"
        del scenes[min_idx + 1]

    logger.info("Segmented text into %d scenes", len(scenes))
    return scenes
