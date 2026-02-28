"""Coaching pipeline — rewrites analysis into friendly explanations."""

from llm.client import generate

MODEL = "qwen3:8b"

PROMPT_TEMPLATE = """You are a friendly chess coach explaining a puzzle to a ~1200 ELO player.

Here is a detailed analysis of the position:

{reasoning}

Rewrite this into a clear, encouraging explanation that:
- Uses simple language (avoid deep engine lines)
- Highlights the key idea in 1-2 sentences first
- Then explains the reasoning step by step
- Keeps it under 150 words

Do not use chess notation beyond basic piece names and square references."""


def rewrite(reasoning: str) -> str:
    """Rewrite technical reasoning into a coaching explanation."""
    prompt = PROMPT_TEMPLATE.format(reasoning=reasoning)
    return generate(MODEL, prompt)
