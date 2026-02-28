"""Thin HTTP client for Ollama's local API."""

import json
import re
import urllib.request
import urllib.error


OLLAMA_BASE_URL = "http://localhost:11434"

# Keep models loaded for 10 minutes to speed up back-to-back calls
DEFAULT_KEEP_ALIVE = "10m"


def generate(
    model: str,
    prompt: str,
    timeout: float = 300.0,
    max_tokens: int | None = None,
) -> str:
    """Send a generate request to Ollama and return the full response text.

    Returns the response text, or raises on connection failure.
    """
    url = f"{OLLAMA_BASE_URL}/api/generate"
    body: dict = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": DEFAULT_KEEP_ALIVE,
    }
    if max_tokens is not None:
        body["options"] = {"num_predict": max_tokens}
    payload = json.dumps(body).encode()

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode())
        return data["response"]


def strip_think_blocks(text: str) -> str:
    """Remove <think>...</think> blocks from model output.

    DeepSeek-R1 and Qwen3 emit internal reasoning in think tags.
    The actual response follows after the closing tag.
    """
    return re.sub(r"<think>.*?</think>\s*", "", text, flags=re.DOTALL).strip()


def is_available() -> bool:
    """Check if Ollama is running."""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=5):
            return True
    except (urllib.error.URLError, OSError):
        return False
