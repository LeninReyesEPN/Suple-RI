from __future__ import annotations

from google import genai

from backend.config import GEMINI_API_KEY

_client = None


def get_client() -> genai.Client:
    """Cliente de Gemini usado únicamente para la generación de respuestas
    (Requerimiento 5) -- los embeddings ahora son locales (backend/embeddings.py)."""
    global _client
    if _client is None:
        if not GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY no configurada.")
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client
