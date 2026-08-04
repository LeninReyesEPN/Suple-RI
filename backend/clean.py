from __future__ import annotations

import re
from collections import Counter

PAGE_NUMBER_RE = re.compile(r"^\s*(page\s*)?\d{1,4}\s*$", re.IGNORECASE)
ROMAN_NUMERAL_RE = re.compile(r"^\s*[ivxlcdm]{1,6}\s*$", re.IGNORECASE)


def clean_pages(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Limpia encabezados/pies de página repetitivos y numeración de página
    (Requerimiento 3.b). Detecta líneas que se repiten en muchas páginas del
    mismo documento (encabezados/pies típicos) y las elimina."""
    line_counts: Counter[str] = Counter()
    per_page_lines: list[list[str]] = []

    for _, text in pages:
        lines = [ln.strip() for ln in text.split("\n")]
        per_page_lines.append(lines)
        for ln in set(lines):
            if ln and len(ln) <= 90:
                line_counts[ln] += 1

    n_pages = max(len(pages), 1)
    repeated_threshold = max(4, int(n_pages * 0.25))
    boilerplate = {ln for ln, count in line_counts.items() if count >= repeated_threshold}

    cleaned_pages = []
    for (page_num, _), lines in zip(pages, per_page_lines):
        kept = []
        for ln in lines:
            stripped = ln.strip()
            if not stripped:
                continue
            if stripped in boilerplate:
                continue
            if PAGE_NUMBER_RE.match(stripped) or ROMAN_NUMERAL_RE.match(stripped):
                continue
            kept.append(ln)
        cleaned_pages.append((page_num, "\n".join(kept)))

    return cleaned_pages
