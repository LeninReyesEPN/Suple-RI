# Servicio Web RAG — Recuperación de Información

Examen de Recuperación (ICCD753, EPN-FIS). Servicio web REST basado en Generación
Aumentada por Recuperación (RAG) que responde preguntas sobre Recuperación de
Información usando como corpus los libros y artículos obligatorios de la asignatura.

**No tiene interfaz gráfica** — se consume vía HTTP (Postman / curl), según lo pide
el enunciado.

## Entrega del examen

- **URL pública del servicio**: https://newfoundland-makers-assembly-von.trycloudflare.com
- **Endpoint principal**: `POST /api/answer`
- **Notebook de entrega**: [`examen_recuperacion_ri.ipynb`](./examen_recuperacion_ri.ipynb)
- **Documentación completa de la API**: [`docs/API.md`](./docs/API.md)
- **Colección Postman**: [`postman/RAG-Recuperacion-Informacion.postman_collection.json`](./postman/RAG-Recuperacion-Informacion.postman_collection.json)
- **Enunciado**: [`ExamenRecuperacion.pdf`](./ExamenRecuperacion.pdf)

## Cómo probarlo

### Con curl

```bash
curl -X POST https://newfoundland-makers-assembly-von.trycloudflare.com/api/answer \
  -H "Content-Type: application/json" \
  -d '{"question": "## Pregunta\n¿Qué es el modelo de espacio vectorial en Recuperación de Información?"}'
```

### Con Postman

1. Importa `postman/RAG-Recuperacion-Informacion.postman_collection.json`.
2. Ya trae la URL pública configurada en la variable `base_url`.
3. Corre las peticiones de ejemplo: health check, pregunta con evidencia suficiente,
   pregunta fuera de dominio (evidencia insuficiente), y los errores 400/422/404.

### Preguntas de ejemplo que funcionan bien (corpus en inglés y español)

- "What is the vector space model in Information Retrieval?"
- "¿Qué es el modelo de espacio vectorial en Recuperación de Información?"
- "How does the Boolean retrieval model work?"
- "¿Cuáles son las medidas de evaluación en sistemas de recuperación de información?"
- "What is BM25 and how does it rank documents?"

Para probar el caso de "evidencia insuficiente" (Requerimiento 6), pregunta algo
fuera de dominio, ej.: "¿Cuál es la mejor receta para un pastel de chocolate?"

## Corpus

| Documento | Tipo | Chunks |
|---|---|---|
| Modern Information Retrieval (Baeza-Yates & Ribeiro-Neto) | Libro obligatorio | 1525 |
| Introduction to Information Retrieval (Manning et al.) | Libro obligatorio | 1522 |
| Recuperación de Información: Modelos, Sistemas y Evaluación (Martínez Méndez) | Libro adicional | 262 |
| Recuperación de información... (Bordignon & Tolosa, Télématique 2010) | Artículo científico | 57 |
| Recuperación de información... (Bordignon & Tolosa, Ciencias de la Información 2007) | Artículo científico | 51 |
| Scientific Information Retrieval (Encyclopedia.com) | Artículo | 11 |
| **Total** | | **3428** |

Los PDFs originales no se incluyen en este repositorio por derechos de autor —
solo se versiona el código del pipeline.

## Estructura

- `backend/` — pipeline de ingesta (extracción, OCR, limpieza, chunking, embeddings,
  FAISS) + API FastAPI (retrieval, re-ranking, generación).
- `deploy/` — unidades `systemd` para el backend y el túnel de Cloudflare.
- `docs/API.md` — documentación completa de la API.
- `postman/` — colección Postman lista para importar.
- `examen_recuperacion_ri.ipynb` — notebook de entrega con todo el proceso documentado.

## Arquitectura de despliegue

AWS EC2 (Ubuntu, `c7i-flex.large`) corriendo el backend como servicio `systemd`,
expuesto a Internet vía **Cloudflare Tunnel** (HTTPS gratuito, sin dominio propio).
Ver [`docs/API.md`](./docs/API.md) para el detalle de la arquitectura.
