from __future__ import annotations

import json

import faiss
import numpy as np

from backend.config import CORPUS_JSON, FAISS_INDEX_PATH, FAISS_MAP_PATH


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1e-9
    return vectors / norms


def build_index(records: list[dict], vectors: np.ndarray) -> None:
    """Indexa los embeddings en una base vectorial FAISS (Requerimiento 3.h).
    Usa producto interno sobre vectores normalizados == similitud coseno."""
    vectors = _normalize(vectors)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(FAISS_INDEX_PATH))

    chunk_ids = [r["chunk_id"] for r in records]
    with open(FAISS_MAP_PATH, "w", encoding="utf-8") as f:
        json.dump(chunk_ids, f)

    with open(CORPUS_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=1)

    print(f"Índice FAISS creado con {index.ntotal} chunks.")


class VectorDB:
    def __init__(self):
        if not FAISS_INDEX_PATH.exists() or not CORPUS_JSON.exists():
            raise FileNotFoundError(
                "El índice FAISS o el corpus no existen. Ejecuta el pipeline de ingesta primero."
            )
        self.index = faiss.read_index(str(FAISS_INDEX_PATH))
        with open(FAISS_MAP_PATH, "r", encoding="utf-8") as f:
            self.chunk_ids = json.load(f)
        with open(CORPUS_JSON, "r", encoding="utf-8") as f:
            records = json.load(f)
        self.records_by_id = {r["chunk_id"]: r for r in records}

    def search(self, query_vector: np.ndarray, top_n: int = 20) -> list[dict]:
        """Consulta la base vectorial y devuelve el top-N con el score de
        recuperación (Requerimiento 4.a-4.d)."""
        vec = _normalize(query_vector.reshape(1, -1).astype("float32"))
        scores, indices = self.index.search(vec, top_n)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            chunk_id = self.chunk_ids[idx]
            record = dict(self.records_by_id[chunk_id])
            record["retrieval_score"] = float(score)
            results.append(record)
        return results
