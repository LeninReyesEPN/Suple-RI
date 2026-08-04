from __future__ import annotations

import json

from backend.chunk import chunk_document
from backend.clean import clean_pages
from backend.config import DOCUMENTS, PROCESSED_DIR
from backend.embeddings import embed_texts
from backend.extract import extract_document
from backend.vector_db import build_index

CHUNKS_RAW_PATH = PROCESSED_DIR / "chunks_raw.json"
EMBEDDINGS_CHECKPOINT_PATH = PROCESSED_DIR / "embeddings_checkpoint.npy"


def cached_extract(doc_meta: dict) -> list[tuple[int, str]]:
    """Cachea las páginas extraídas por documento en disco -- crucial para no
    tener que repetir el OCR (~20+ min para el libro escaneado) si un paso
    posterior del pipeline falla."""
    cache_path = PROCESSED_DIR / f"pages_{doc_meta['doc_id']}.json"
    if cache_path.exists():
        with open(cache_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        print(f"  (usando páginas cacheadas de {cache_path.name})")
        return [(item[0], item[1]) for item in data]

    pages = extract_document(doc_meta)
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(pages, f, ensure_ascii=False)
    return pages


def build_chunks() -> list[dict]:
    if CHUNKS_RAW_PATH.exists():
        print(f"Usando chunks cacheados de {CHUNKS_RAW_PATH.name}")
        with open(CHUNKS_RAW_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    all_records: list[dict] = []
    for doc_meta in DOCUMENTS:
        print(f"\n=== Procesando: {doc_meta['title']} ({doc_meta['doc_id']}) ===")
        pages = cached_extract(doc_meta)
        print(f"  {len(pages)} páginas extraídas.")

        non_empty = sum(1 for _, t in pages if t.strip())
        print(f"  {non_empty} páginas con texto no vacío.")

        cleaned = clean_pages(pages)
        records = chunk_document(doc_meta, cleaned)
        print(f"  {len(records)} chunks generados.")
        all_records.extend(records)

    print(f"\nTotal de chunks en el corpus: {len(all_records)}")
    with open(CHUNKS_RAW_PATH, "w", encoding="utf-8") as f:
        json.dump(all_records, f, ensure_ascii=False, indent=1)

    return all_records


def run_ingest():
    all_records = build_chunks()

    print("Generando embeddings...")
    texts = [r["text"] for r in all_records]
    vectors = embed_texts(
        texts, task_type="RETRIEVAL_DOCUMENT", batch_size=100, checkpoint_path=EMBEDDINGS_CHECKPOINT_PATH
    )

    print("Construyendo índice FAISS...")
    build_index(all_records, vectors)
    EMBEDDINGS_CHECKPOINT_PATH.unlink(missing_ok=True)
    print("Ingesta completada.")


if __name__ == "__main__":
    run_ingest()
