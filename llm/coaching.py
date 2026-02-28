"""Coaching pipeline — rewrites analysis into friendly explanations."""

from llm.client import generate, strip_think_blocks

MODEL = "qwen3:8b"

PROMPT_TEMPLATE = """You are a friendly chess coach explaining a puzzle to a ~1200 ELO player.

The correct move was: {correct_move_san}
The player's move was: {user_move_san}

Here is a detailed analysis of the position:

{reasoning}

Rewrite this into a clear, encouraging explanation that:
- Uses simple language (avoid deep engine lines)
- Highlights the key idea in 1-2 sentences first
- Then explains the reasoning step by step
- Keeps it under 150 words

IMPORTANT: When referencing moves, use EXACTLY the notation provided above (e.g. "{correct_move_san}"). Do not change square names or piece letters.
Do not use chess notation beyond basic piece names and square references.

/no_think"""


def rewrite(reasoning: str, correct_move_san: str, user_move_san: str) -> str:
    """Rewrite technical reasoning into a coaching explanation."""
    prompt = PROMPT_TEMPLATE.format(
        reasoning=reasoning,
        correct_move_san=correct_move_san,
        user_move_san=user_move_san,
    )
    # 512 tokens is plenty for a ~150 word explanation. No thinking needed.
    raw = generate(MODEL, prompt, max_tokens=512)
    return strip_think_blocks(raw)
