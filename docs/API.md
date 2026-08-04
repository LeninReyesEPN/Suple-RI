# Documentación de la API — RAG de Recuperación de Información

## 1. Descripción general

Servicio web basado en Generación Aumentada por Recuperación (RAG) que responde
preguntas sobre Recuperación de Información utilizando como corpus:

- Baeza-Yates, R.; Ribeiro-Neto, B. — *Modern Information Retrieval*
- Manning, C. D.; Raghavan, P.; Schütze, H. — *Introduction to Information Retrieval*
- Martínez Méndez, F. J. — *Recuperación de Información: Modelos, Sistemas y Evaluación* (libro adicional)
- 2 artículos de Redalyc (Bordignon & Tolosa) + 1 entrada de Encyclopedia.com

La generación de respuestas se realiza **exclusivamente** a partir de la evidencia
recuperada del corpus. Si no hay evidencia suficiente, el servicio lo indica
explícitamente en vez de inventar una respuesta.

## 2. Arquitectura

```
Cliente (Postman / curl)
      │  HTTPS
      ▼
Cloudflare Tunnel
      │
      ▼
FastAPI (uvicorn, puerto 8000, EC2)
      │
      ├── identify_question()      -> extrae la pregunta del Markdown recibido
      ├── embeddings.embed_query() -> modelo local (paraphrase-multilingual-MiniLM-L12-v2)
      ├── VectorDB.search()        -> FAISS (IndexFlatIP, similitud coseno) -> score de recuperación
      ├── rerank()                 -> CrossEncoder (ms-marco-MiniLM-L-6-v2) -> score de re-ranking
      └── generate_answer()        -> Gemini (gemini-2.5-flash), grounded en el top-k
```

Pipeline de ingesta (offline, una sola vez): extracción de texto/OCR → limpieza de
encabezados/pies de página → chunking con página y sección → embeddings → índice FAISS.

## 3. Endpoints

### `GET /api/health`

Verifica que el servicio y la base vectorial estén disponibles.

**Respuesta 200:**
```json
{ "status": "healthy" }
```

**Respuesta 503** (índice no disponible):
```json
{ "status": "unavailable", "detail": "El índice vectorial no está disponible." }
```

### `POST /api/answer`

Endpoint principal. Recibe una pregunta en formato Markdown y devuelve la
respuesta generada con sus referencias bibliográficas.

**Parámetros del cuerpo (JSON):**

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `question` | string (Markdown) | Sí | Contenido en Markdown que incluye la pregunta a responder. Puede incluir encabezados, listas, énfasis, etc. — el servicio identifica la pregunta dentro del contenido. |

**Ejemplo de solicitud:**
```json
{
  "question": "## Pregunta 3\n¿Qué diferencia existe entre el modelo booleano y el modelo de espacio vectorial?"
}
```

**Respuesta 200 (éxito):**
```json
{
  "question_identified": "¿Qué diferencia existe entre el modelo booleano y el modelo de espacio vectorial?",
  "answer": "Según los documentos recuperados, el modelo booleano ... [Chunk 1] ... mientras que el modelo de espacio vectorial ... [Chunk 3].",
  "insufficient_evidence": false,
  "references": [
    {
      "chunk_id": "manning-ir_p45_0102_a1b2c3",
      "document_title": "Introduction to Information Retrieval",
      "authors": "Manning, C. D.; Raghavan, P.; Schütze, H.",
      "page_range": "45",
      "section": "6.2 Term frequency and weighting",
      "chunk_text": "...",
      "retrieval_score": 0.812,
      "rerank_score": 5.43
    }
  ]
}
```

**Respuesta 200 (evidencia insuficiente):**
```json
{
  "question_identified": "¿Cuál es la mejor receta para un pastel de chocolate?",
  "answer": "El corpus no contiene evidencia suficiente para responder esta consulta con certeza.",
  "insufficient_evidence": true,
  "references": [ ... evidencia recuperada aunque no fue suficiente ... ]
}
```

**Respuesta 400** (falta el campo `question` o está vacío):
```json
{ "error": "El campo 'question' es obligatorio y no puede estar vacío." }
```

**Respuesta 422** (no se identificó ninguna pregunta en el contenido):
```json
{ "error": "No fue posible identificar una pregunta en el contenido recibido." }
```

**Respuesta 500** (error interno):
```json
{ "error": "Error interno del servidor: <detalle>" }
```

**Respuesta 503** (modelo o base vectorial no disponibles):
```json
{ "error": "La base vectorial no está disponible: <detalle>" }
```

## 4. Códigos de estado HTTP

| Código | Significado |
|---|---|
| 200 | Solicitud procesada correctamente. |
| 400 | Solicitud inválida o ausencia del campo `question`. |
| 404 | Endpoint o recurso no encontrado. |
| 422 | La solicitud es válida, pero no fue posible identificar una pregunta en el contenido recibido. |
| 500 | Error interno del servidor. |
| 503 | El modelo generativo, la base vectorial o algún componente requerido no está disponible. |

## 5. Ejemplo con `curl`

```bash
curl -X POST https://newfoundland-makers-assembly-von.trycloudflare.com/api/answer \
  -H "Content-Type: application/json" \
  -d '{"question": "## Pregunta\n¿Qué es el algoritmo BM25?"}'
```

## 6. Ejemplo con Postman

Ver la colección [`postman/RAG-Recuperacion-Informacion.postman_collection.json`](../postman/RAG-Recuperacion-Informacion.postman_collection.json).
Incluye: health check, pregunta con evidencia suficiente, pregunta fuera de dominio
(evidencia insuficiente), y los errores 400/422/404.
