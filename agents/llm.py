"""Local Ollama adapter. No API key or paid inference service required."""
import json
import requests
from config import LLM_PROVIDER, OLLAMA_BASE_URL, OLLAMA_MODEL, REQUEST_TIMEOUT


def generate_text(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
    if LLM_PROVIDER != "ollama":
        raise ValueError("This keyless build currently supports LLM_PROVIDER=ollama only.")

    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "format": "json",
        "options": {"temperature": temperature},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
    except requests.ConnectionError as exc:
        raise RuntimeError(
            "Cannot reach Ollama. Install Ollama, start it, then run "
            f"'ollama pull {OLLAMA_MODEL}'."
        ) from exc
    except requests.Timeout as exc:
        raise RuntimeError(
            "The local model timed out. Try a smaller model or increase OLLAMA_TIMEOUT."
        ) from exc

    text = response.json().get("message", {}).get("content", "")
    if not text.strip():
        raise RuntimeError("Ollama returned an empty response.")
    return text


def generate_json(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> dict:
    raw = generate_text(system_prompt, user_prompt, temperature)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(raw[start:end + 1])
            except json.JSONDecodeError:
                pass
        raise ValueError("The local model did not return valid JSON. Please retry.")
