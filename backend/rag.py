from __future__ import annotations

from backend.config import GENERATION_MODEL, INSUFFICIENT_EVIDENCE_THRESHOLD
from backend.embeddings import embed_query
from backend.llm_client import get_client
from backend.rerank import rerank
from backend.vector_db import VectorDB

TOP_N_RETRIEVAL = 20
TOP_K_FINAL = 5

# Frases que el propio modelo generador usa cuando decide, al redactar, que la
# evidencia no responde realmente la pregunta -- aunque el score de
# recuperación/re-ranking haya superado el umbral. Se usan como una segunda
# verificación para no contradecir el propio texto de la respuesta.
_INSUFFICIENT_PHRASES = (
    "insuficiente",
    "insufficient",
    "no es posible responder",
    "no se puede responder",
    "cannot be answered",
)


def _answer_admits_insufficiency(answer: str) -> bool:
    lowered = answer.lower()
    return any(phrase in lowered for phrase in _INSUFFICIENT_PHRASES)

_vector_db: VectorDB | None = None


def get_vector_db() -> VectorDB:
    global _vector_db
    if _vector_db is None:
        _vector_db = VectorDB()
    return _vector_db


def build_prompt(question: str, evidences: list[dict]) -> str:
    context_blocks = []
    for i, ev in enumerate(evidences, start=1):
        context_blocks.append(
            f"[Chunk {i} | id={ev['chunk_id']} | {ev['title']} | pág. {ev['page_start']}]\n{ev['text']}"
        )
    context = "\n\n".join(context_blocks)

    return f"""Eres un asistente académico de Recuperación de Información. Responde la
pregunta del usuario ÚNICAMENTE con base en los fragmentos de evidencia
proporcionados a continuación. No utilices conocimiento externo que no pueda
verificarse con estos fragmentos. Si la evidencia es insuficiente o no
responde la pregunta, dilo explícitamente en vez de inventar una respuesta.
Cuando uses información de un fragmento, cita su número entre corchetes,
por ejemplo [Chunk 1].

EVIDENCIA:
{context}

PREGUNTA:
{question}

RESPUESTA (basada únicamente en la evidencia anterior):"""


def generate_answer(question: str, evidences: list[dict]) -> str:
    if not evidences:
        return "El corpus no contiene evidencia suficiente para responder esta consulta."

    client = get_client()
    prompt = build_prompt(question, evidences)
    response = client.models.generate_content(model=GENERATION_MODEL, contents=prompt)
    return response.text.strip()


def answer_question(question: str) -> dict:
    """Ejecuta el pipeline completo de retrieval + re-ranking + generación
    (Requerimientos 4, 5 y 6)."""
    db = get_vector_db()

    query_vector = embed_query(question)
    candidates = db.search(query_vector, top_n=TOP_N_RETRIEVAL)
    reranked = rerank(question, candidates)
    top_k = reranked[:TOP_K_FINAL]

    best_score = top_k[0]["rerank_score"] if top_k else float("-inf")
    insufficient_evidence = best_score < INSUFFICIENT_EVIDENCE_THRESHOLD

    evidences_for_prompt = [] if insufficient_evidence else top_k
    answer = generate_answer(question, evidences_for_prompt)

    # El modelo generador puede, al redactar, notar que la evidencia no
    # responde realmente la pregunta aunque el score haya superado el
    # umbral -- en ese caso el flag debe reflejar lo que dice el texto.
    if not insufficient_evidence and _answer_admits_insufficiency(answer):
        insufficient_evidence = True

    references = [
        {
            "chunk_id": ev["chunk_id"],
            "document_title": ev["title"],
            "authors": ev["authors"],
            "page_range": (
                f"{ev['page_start']}"
                if ev["page_start"] == ev["page_end"]
                else f"{ev['page_start']}-{ev['page_end']}"
            ),
            "section": ev.get("section"),
            "chunk_text": ev["text"],
            "retrieval_score": ev["retrieval_score"],
            "rerank_score": ev["rerank_score"],
        }
        for ev in top_k
    ]

    return {
        "answer": answer,
        "references": references,
        "insufficient_evidence": insufficient_evidence,
    }
