"""Thin HTTP client for Ollama's local API."""

import json
import urllib.request
import urllib.error


OLLAMA_BASE_URL = "http://localhost:11434"


def generate(model: str, prompt: str, timeout: float = 120.0) -> str:
    """Send a generate request to Ollama and return the full response text.

    Returns the response text, or raises on connection failure.
    """
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode())
        return data["response"]


def is_available() -> bool:
    """Check if Ollama is running."""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=5):
            return True
    except (urllib.error.URLError, OSError):
        return False
