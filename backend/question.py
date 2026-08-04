from __future__ import annotations

import re

# Elimina sintaxis básica de Markdown (encabezados, énfasis, código, enlaces,
# viñetas) para poder analizar el contenido como texto plano.
_MD_HEADER = re.compile(r"^\s{0,3}#{1,6}\s*", re.MULTILINE)
_MD_EMPHASIS = re.compile(r"(\*\*\*|\*\*|\*|__|_|`)")
_MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_MD_BULLET = re.compile(r"^\s*([-*+]|\d+[.)])\s+", re.MULTILINE)

# Una "oración pregunta" es cualquier tramo de texto que termine en '?' y que
# opcionalmente empiece con '¿' (español) — capturamos desde el inicio del
# texto o desde el final de la oración/línea anterior.
_QUESTION_RE = re.compile(r"([¿]?[^.?!\n]*\?)")


def markdown_to_text(markdown: str) -> str:
    text = _MD_HEADER.sub("", markdown)
    text = _MD_LINK.sub(r"\1", text)
    text = _MD_EMPHASIS.sub("", text)
    text = _MD_BULLET.sub("", text)
    return text.strip()


def identify_question(markdown: str) -> str | None:
    """Identifica la pregunta dentro del contenido Markdown recibido
    (Requerimiento 1: 'la pregunta identificada'; código 422 si no se
    encuentra ninguna)."""
    if not markdown or not markdown.strip():
        return None

    text = markdown_to_text(markdown)
    matches = [m.strip() for m in _QUESTION_RE.findall(text) if m.strip()]
    matches = [m for m in matches if len(m) > 5]

    if not matches:
        return None

    # Si hay varias, se asume que la más larga es la pregunta principal
    # (las demás suelen ser fragmentos incidentales de la misma oración).
    return max(matches, key=len)
