from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.config import CORPUS_JSON, FAISS_INDEX_PATH
from backend.question import identify_question
from backend.rag import answer_question

app = FastAPI(
    title="RAG de Recuperación de Información",
    description=(
        "Servicio web basado en Generación Aumentada por Recuperación (RAG) que "
        "responde preguntas sobre Recuperación de Información utilizando "
        "bibliografía académica (Baeza-Yates & Ribeiro-Neto, Manning et al., y "
        "fuentes complementarias)."
    ),
    version="1.0.0",
)


class AnswerRequest(BaseModel):
    question: str | None = None


# La especificación exige 400 (no 422) cuando falta el campo "question" en la
# solicitud, así que sobreescribimos el manejador por defecto de FastAPI para
# errores de validación del cuerpo (que normalmente devuelve 422).
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"error": "Solicitud inválida: verifica el formato del cuerpo JSON."},
    )


# Unifica el formato de error de los 404 (por defecto FastAPI devuelve
# {"detail": "Not Found"}) con el resto de la API, que usa {"error": "..."}.
# Nota: el 404 de ruta no encontrada lo lanza starlette.exceptions.HTTPException
# directamente (una clase distinta de fastapi.HTTPException en esta versión),
# por eso se registra el handler sobre la clase base de Starlette.
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.get("/api/health")
async def health_check():
    if not FAISS_INDEX_PATH.exists() or not CORPUS_JSON.exists():
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "detail": "El índice vectorial no está disponible."},
        )
    return {"status": "healthy"}


@app.post("/api/answer")
async def answer_endpoint(request: AnswerRequest):
    if not request.question or not request.question.strip():
        return JSONResponse(
            status_code=400,
            content={"error": "El campo 'question' es obligatorio y no puede estar vacío."},
        )

    question = identify_question(request.question)
    if question is None:
        return JSONResponse(
            status_code=422,
            content={"error": "No fue posible identificar una pregunta en el contenido recibido."},
        )

    try:
        result = answer_question(question)
    except FileNotFoundError as e:
        return JSONResponse(
            status_code=503,
            content={"error": f"La base vectorial no está disponible: {e}"},
        )
    except RuntimeError as e:
        return JSONResponse(
            status_code=503,
            content={"error": f"El modelo generativo no está disponible: {e}"},
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error interno del servidor: {e}"},
        )

    return {
        "question_identified": question,
        "answer": result["answer"],
        "insufficient_evidence": result["insufficient_evidence"],
        "references": result["references"],
    }
