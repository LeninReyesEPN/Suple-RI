from __future__ import annotations

import re
from pathlib import Path

import pdfplumber
from bs4 import BeautifulSoup

from backend.config import RAW_DIR


def extract_text_pdf(path: Path) -> list[tuple[int, str]]:
    """Extrae texto por página de un PDF con capa de texto (Requerimiento 3.a, 3.d)."""
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            # x_tolerance bajo evita que pdfplumber pegue palabras sin espacio
            # en PDFs con kerning ajustado (ej. Introduction to Information Retrieval).
            text = page.extract_text(x_tolerance=1) or ""
            pages.append((i, text))
    return pages


def extract_ocr_pdf(path: Path, lang: str = "eng") -> list[tuple[int, str]]:
    """Extrae texto por página vía OCR para PDFs escaneados sin capa de texto."""
    import pytesseract
    from pdf2image import convert_from_path

    pages = []
    # Convertir en lotes para no cargar las 500+ páginas en memoria a la vez.
    batch_size = 25
    with pdfplumber.open(path) as pdf:
        n_pages = len(pdf.pages)

    for start in range(1, n_pages + 1, batch_size):
        end = min(start + batch_size - 1, n_pages)
        images = convert_from_path(path, dpi=200, first_page=start, last_page=end)
        for offset, image in enumerate(images):
            page_num = start + offset
            text = pytesseract.image_to_string(image, lang=lang)
            pages.append((page_num, text))
            print(f"  OCR página {page_num}/{n_pages}")
    return pages


def extract_html(path: Path) -> list[tuple[int, str]]:
    """Extrae el texto principal de una página HTML guardada (un solo 'documento', página 1)."""
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return [(1, text)]


def extract_document(doc_meta: dict) -> list[tuple[int, str]]:
    path = RAW_DIR / doc_meta["filename"]
    extraction = doc_meta["extraction"]
    if extraction == "text":
        return extract_text_pdf(path)
    if extraction == "ocr":
        return extract_ocr_pdf(path, lang="eng")
    if extraction == "html":
        return extract_html(path)
    raise ValueError(f"Tipo de extracción desconocido: {extraction}")
