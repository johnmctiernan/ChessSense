"""Reasoning pipeline using DeepSeek-R1 via Ollama."""

from llm.client import generate

MODEL = "deepseek-r1:8b"

PROMPT_TEMPLATE = """You are a chess analysis engine. Analyze this puzzle position.

Position (FEN): {fen}

The player should have played: {correct_move}
Instead, the player played: {user_move}

The full correct solution line is: {solution_line}

Provide structured reasoning:
1. What is the tactical theme or idea behind the correct move?
2. What does the correct move threaten or accomplish?
3. Why doesn't the player's move work as well?
4. What should the player look for in similar positions?

Be specific about piece positions and concrete variations."""


def analyze(
    fen: str,
    correct_move: str,
    user_move: str,
    solution_line: str,
) -> str:
    """Get structured reasoning about why the correct move works."""
    prompt = PROMPT_TEMPLATE.format(
        fen=fen,
        correct_move=correct_move,
        user_move=user_move,
        solution_line=solution_line,
    )
    return generate(MODEL, prompt)
