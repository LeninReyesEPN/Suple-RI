from __future__ import annotations

from sentence_transformers import CrossEncoder

from backend.config import RERANK_MODEL

_model = None


def get_model() -> CrossEncoder:
    global _model
    if _model is None:
        _model = CrossEncoder(RERANK_MODEL)
    return _model


def rerank(query: str, candidates: list[dict]) -> list[dict]:
    """Re-ordena los candidatos recuperados con un cross-encoder, asignando un
    score de re-ranking distinto e independiente del score de recuperación
    inicial (Requerimiento 4, párrafo de re-ranking)."""
    if not candidates:
        return []

    model = get_model()
    pairs = [(query, c["text"]) for c in candidates]
    scores = model.predict(pairs)

    reranked = []
    for candidate, score in zip(candidates, scores):
        item = dict(candidate)
        item["rerank_score"] = float(score)
        reranked.append(item)

    reranked.sort(key=lambda c: c["rerank_score"], reverse=True)
    return reranked
