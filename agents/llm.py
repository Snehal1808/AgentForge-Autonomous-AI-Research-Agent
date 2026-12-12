"""Provider-neutral LLM adapter for local Ollama and hosted Gemini.

Gemini can be used on Streamlit Community Cloud with a free-tier AI Studio key.
Ollama remains the default for local development.
"""
import json
import requests

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    LLM_PROVIDER,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    REQUEST_TIMEOUT,
)


def _generate_ollama(system_prompt: str, user_prompt: str, temperature: float) -> str:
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
            "Cannot reach Ollama. Start Ollama and run "
            f"'ollama pull {OLLAMA_MODEL}'."
        ) from exc
    except requests.Timeout as exc:
        raise RuntimeError(
            "The local model timed out. Try a smaller model or increase LLM_TIMEOUT."
        ) from exc

    content = response.json().get("message", {}).get("content", "")
    if not content.strip():
        raise RuntimeError("Ollama returned an empty response.")
    return content


def _generate_gemini(system_prompt: str, user_prompt: str, temperature: float) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "Gemini is selected but GEMINI_API_KEY is missing. Add it to "
            "Streamlit Cloud > Manage app > Settings > Secrets."
        )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
        },
    }
    try:
        response = requests.post(
            url,
            headers={"x-goog-api-key": GEMINI_API_KEY},
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
        if response.status_code == 429:
            raise RuntimeError(
                "Gemini free-tier rate limit reached. Wait briefly and retry, "
                "or reduce the research depth/results per question."
            )
        response.raise_for_status()
    except requests.Timeout as exc:
        raise RuntimeError("Gemini request timed out. Please retry.") from exc
    except requests.RequestException as exc:
        detail = ""
        if getattr(exc, "response", None) is not None:
            try:
                detail = exc.response.json().get("error", {}).get("message", "")
            except Exception:
                detail = ""
        raise RuntimeError(
            "Gemini request failed. Check the API key, model availability and quota."
            + (f" Details: {detail}" if detail else "")
        ) from exc

    data = response.json()
    candidates = data.get("candidates") or []
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    content = "\n".join(part.get("text", "") for part in parts if part.get("text"))
    if not content.strip():
        raise RuntimeError(
            "Gemini returned no text. The request may have been blocked; try a different query."
        )
    return content


def generate_text(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
    if LLM_PROVIDER == "ollama":
        return _generate_ollama(system_prompt, user_prompt, temperature)
    if LLM_PROVIDER == "gemini":
        return _generate_gemini(system_prompt, user_prompt, temperature)
    raise ValueError(
        f"Unsupported LLM_PROVIDER '{LLM_PROVIDER}'. Choose 'ollama' or 'gemini'."
    )


def generate_json(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> dict:
    raw = generate_text(system_prompt, user_prompt, temperature)
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("The model did not return valid JSON. Please retry.")
        try:
            parsed = json.loads(raw[start:end + 1])
        except json.JSONDecodeError as exc:
            raise ValueError("The model did not return valid JSON. Please retry.") from exc
    if not isinstance(parsed, dict):
        raise ValueError("The model response must be a JSON object. Please retry.")
    return parsed
