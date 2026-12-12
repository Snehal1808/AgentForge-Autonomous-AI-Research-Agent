import os
from dotenv import load_dotenv

load_dotenv()


def _secret(name: str, default: str = "") -> str:
    """Read a value from environment variables or Streamlit Cloud secrets."""
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return str(st.secrets.get(name, default))
    except Exception:
        return default


GEMINI_API_KEY = _secret("GEMINI_API_KEY")
# Prefer Gemini automatically when a hosted key is configured; otherwise stay local.
_default_provider = "gemini" if GEMINI_API_KEY else "ollama"
LLM_PROVIDER = _secret("LLM_PROVIDER", _default_provider).strip().lower()
OLLAMA_BASE_URL = _secret("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = _secret("OLLAMA_MODEL", "qwen2.5:3b")
GEMINI_MODEL = _secret("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Migrate the previously documented model automatically if it remains in Streamlit Secrets.
if GEMINI_MODEL in {"gemini-2.5-flash", "models/gemini-2.5-flash"}:
    GEMINI_MODEL = "gemini-3.5-flash-lite"
REQUEST_TIMEOUT = int(_secret("LLM_TIMEOUT", _secret("OLLAMA_TIMEOUT", "180")))
