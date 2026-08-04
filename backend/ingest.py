from __future__ import annotations

from backend.chunk import chunk_document
from backend.clean import clean_pages
from backend.config import DOCUMENTS
from backend.embeddings import embed_texts
from backend.extract import extract_document
from backend.vector_db import build_index


def run_ingest():
    all_records: list[dict] = []

    for doc_meta in DOCUMENTS:
        print(f"\n=== Procesando: {doc_meta['title']} ({doc_meta['doc_id']}) ===")
        pages = extract_document(doc_meta)
        print(f"  {len(pages)} páginas extraídas.")

        non_empty = sum(1 for _, t in pages if t.strip())
        print(f"  {non_empty} páginas con texto no vacío.")

        cleaned = clean_pages(pages)
        records = chunk_document(doc_meta, cleaned)
        print(f"  {len(records)} chunks generados.")
        all_records.extend(records)

    print(f"\nTotal de chunks en el corpus: {len(all_records)}")
    print("Generando embeddings...")
    texts = [r["text"] for r in all_records]
    vectors = embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")

    print("Construyendo índice FAISS...")
    build_index(all_records, vectors)
    print("Ingesta completada.")


if __name__ == "__main__":
    run_ingest()
