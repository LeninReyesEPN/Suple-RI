from __future__ import annotations

import re
import uuid

from backend.config import CHUNK_OVERLAP_CHARS, CHUNK_SIZE_CHARS

HEADING_PATTERNS = [
    re.compile(r"^(chapter|capítulo)\s+\d+[:.\s]", re.IGNORECASE),
    re.compile(r"^\d{1,2}(\.\d{1,2}){0,2}\s+[A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñ ,:\-]{3,80}$"),
]


def detect_heading(line: str) -> str | None:
    stripped = line.strip()
    if not stripped or len(stripped) > 90:
        return None
    for pattern in HEADING_PATTERNS:
        if pattern.match(stripped):
            return stripped
    return None


def is_legible(text: str, min_alpha_ratio: float = 0.55) -> bool:
    """Descarta fragmentos dominados por ruido de OCR (típicamente las líneas de
    puntos de tablas de contenido: '... 2... 2 ee 1'), midiendo la proporción de
    caracteres alfabéticos sobre el total de caracteres no-espacio."""
    stripped = text.strip()
    if len(stripped) < 20:
        return False
    non_space = [c for c in stripped if not c.isspace()]
    if not non_space:
        return False
    alpha = sum(1 for c in non_space if c.isalpha())
    return (alpha / len(non_space)) >= min_alpha_ratio


def chunk_text(text: str, size: int = CHUNK_SIZE_CHARS, overlap: int = CHUNK_OVERLAP_CHARS) -> list[str]:
    """Divide texto en fragmentos de tamaño fijo con solapamiento, cortando en
    saltos de párrafo cuando sea posible (Requerimiento 3.e)."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + size, n)
        if end < n:
            break_point = text.rfind("\n\n", start, end)
            if break_point == -1 or break_point <= start + size // 2:
                break_point = text.rfind(". ", start, end)
            if break_point != -1 and break_point > start + size // 2:
                end = break_point + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def chunk_document(doc_meta: dict, cleaned_pages: list[tuple[int, str]]) -> list[dict]:
    """Convierte las páginas limpias de un documento en chunks con metadata
    completa: doc_id, página(s), sección/capítulo detectado, id único
    (Requerimientos 3.c, 3.d, 3.e, 3.f)."""
    doc_id = doc_meta["doc_id"]
    records = []
    current_section = None
    chunk_index = 0

    for page_num, page_text in cleaned_pages:
        for line in page_text.split("\n"):
            heading = detect_heading(line)
            if heading:
                current_section = heading

        for piece in chunk_text(page_text):
            if not is_legible(piece):
                continue
            chunk_id = f"{doc_id}_p{page_num}_{chunk_index:04d}_{uuid.uuid4().hex[:6]}"
            records.append({
                "chunk_id": chunk_id,
                "doc_id": doc_id,
                "title": doc_meta["title"],
                "authors": doc_meta["authors"],
                "year": doc_meta["year"],
                "doc_type": doc_meta["doc_type"],
                "page_start": page_num,
                "page_end": page_num,
                "section": current_section,
                "text": piece,
            })
            chunk_index += 1

    return records
