"""
Thin wrapper around the Anthropic Messages API. Requires ANTHROPIC_API_KEY (from
console.anthropic.com — a separate product/billing from any claude.ai subscription).

Both call sites (analysis.py::llm_classify_calls, faq_gen.py::llm_generate_faq) ask the
model to return JSON only, and this module strips code-fence wrapping and parses it.
If the key isn't set, callers should not import/call this — they check config.LLM_ENABLED
first and fall back to the offline logic.
"""
import json
import re
import requests
from . import config

API_URL = "https://api.anthropic.com/v1/messages"


class LLMError(Exception):
    pass


def call(system: str, user: str, max_tokens: int = 2000) -> str:
    if not config.LLM_ENABLED:
        raise LLMError("ANTHROPIC_API_KEY is not set")

    resp = requests.post(
        API_URL,
        headers={
            "x-api-key": config.ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": config.ANTHROPIC_MODEL,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        },
        timeout=60,
    )
    if resp.status_code != 200:
        raise LLMError(f"Anthropic API error {resp.status_code}: {resp.text[:500]}")

    data = resp.json()
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    if not text:
        raise LLMError(f"No text content in Anthropic response: {data}")
    return text


def call_json(system: str, user: str, max_tokens: int = 2000):
    """Calls the model expecting a pure-JSON response, and parses it (tolerates ```json fences)."""
    text = call(system, user, max_tokens=max_tokens)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise LLMError(f"Model did not return valid JSON: {e}\nRaw: {text[:500]}")
