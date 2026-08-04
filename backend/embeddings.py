from __future__ import annotations

from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from backend.config import LOCAL_EMBEDDING_MODEL

_model = None


def get_model() -> SentenceTransformer:
    """Modelo de embeddings local (Requerimiento 3.g). Se usa un modelo
    multilingüe porque el corpus mezcla documentos en inglés (Manning,
    Baeza-Yates, Encyclopedia.com) y en español (Martínez Méndez, Bordignon &
    Tolosa). Corre en CPU, sin depender de ninguna cuota externa."""
    global _model
    if _model is None:
        print(f"Cargando modelo de embeddings local: {LOCAL_EMBEDDING_MODEL}...")
        _model = SentenceTransformer(LOCAL_EMBEDDING_MODEL)
    return _model


def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
    batch_size: int = 32,
    checkpoint_path: Path | None = None,
) -> np.ndarray:
    """Genera embeddings para una lista de textos con un modelo local
    (Requerimiento 3.g). El parámetro task_type se conserva por compatibilidad
    con el resto del pipeline, aunque el modelo local no lo distingue."""
    model = get_model()
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    print(f"  Embeddings generados: {len(texts)}/{len(texts)}")
    return vectors.astype("float32")


def embed_query(query: str) -> np.ndarray:
    return embed_texts([query], task_type="RETRIEVAL_QUERY")[0]
