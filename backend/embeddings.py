from __future__ import annotations

import time

import numpy as np
from google import genai
from google.genai import types

from backend.config import EMBEDDING_MODEL, GEMINI_API_KEY

_client = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        if not GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY no configurada.")
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT", batch_size: int = 32) -> np.ndarray:
    """Genera embeddings para una lista de textos usando la API de embeddings
    de Gemini (Requerimiento 3.g). task_type debe ser RETRIEVAL_DOCUMENT para
    los chunks del corpus y RETRIEVAL_QUERY para las consultas."""
    client = get_client()
    vectors: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        for attempt in range(5):
            try:
                response = client.models.embed_content(
                    model=EMBEDDING_MODEL,
                    contents=batch,
                    config=types.EmbedContentConfig(task_type=task_type),
                )
                vectors.extend([e.values for e in response.embeddings])
                break
            except Exception as e:
                wait = 2 ** attempt
                print(f"  Error embebiendo batch (intento {attempt + 1}): {e} -- reintentando en {wait}s")
                time.sleep(wait)
        else:
            raise RuntimeError("No se pudo generar embeddings tras varios reintentos.")
        print(f"  Embeddings generados: {min(start + batch_size, len(texts))}/{len(texts)}")

    return np.array(vectors, dtype="float32")


def embed_query(query: str) -> np.ndarray:
    return embed_texts([query], task_type="RETRIEVAL_QUERY")[0]
