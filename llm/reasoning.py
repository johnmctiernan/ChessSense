"""Reasoning pipeline using DeepSeek-R1 via Ollama."""

from llm.client import generate, strip_think_blocks

MODEL = "deepseek-r1:14b"

PROMPT_TEMPLATE = """You are a chess analysis engine. Analyze this puzzle position.

Position (FEN): {fen}

The player should have played: {correct_move_san} (from {correct_move_from} to {correct_move_to})
Instead, the player played: {user_move_san} (from {user_move_from} to {user_move_to})

The full correct solution line is: {solution_line_san}

CRITICAL RULES:
- When referring to moves, use EXACTLY the notation given above. Do not alter square names or piece letters.
- The correct move is exactly "{correct_move_san}" — copy it verbatim when referencing it.
- The player's move is exactly "{user_move_san}" — copy it verbatim when referencing it.
- B = Bishop, N = Knight, R = Rook, Q = Queen, K = King. Moves without a piece prefix are pawn moves.
- Derive all square references from the FEN. Files are a-h (left to right for white), ranks are 1-8.

Provide structured reasoning:
1. What is the tactical theme or idea behind the correct move?
2. What does the correct move threaten or accomplish?
3. Why doesn't the player's move work as well?
4. What should the player look for in similar positions?

Be specific about piece positions and concrete variations."""


def analyze(
    fen: str,
    correct_move_san: str,
    correct_move_from: str,
    correct_move_to: str,
    user_move_san: str,
    user_move_from: str,
    user_move_to: str,
    solution_line_san: str,
) -> str:
    """Get structured reasoning about why the correct move works."""
    prompt = PROMPT_TEMPLATE.format(
        fen=fen,
        correct_move_san=correct_move_san,
        correct_move_from=correct_move_from,
        correct_move_to=correct_move_to,
        user_move_san=user_move_san,
        user_move_from=user_move_from,
        user_move_to=user_move_to,
        solution_line_san=solution_line_san,
    )
    # Cap total tokens — R1's think block can be very long.
    # 2048 gives enough room for think + a solid analysis after it.
    raw = generate(MODEL, prompt, max_tokens=2048)
    return strip_think_blocks(raw)
