import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
load_dotenv(BASE_DIR / ".env")

RAW_DIR = PROJECT_ROOT / "corpus" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "corpus" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

CORPUS_JSON = PROCESSED_DIR / "corpus.json"
FAISS_INDEX_PATH = PROCESSED_DIR / "faiss.index"
FAISS_MAP_PATH = PROCESSED_DIR / "faiss.index.map"

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GENERATION_MODEL = "gemini-2.5-flash"
# Modelo local de embeddings (sin cuota externa) -- multilingüe porque el
# corpus mezcla documentos en inglés y en español.
LOCAL_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# Documentos obligatorios/complementarios del corpus (Requerimiento 2 del examen).
DOCUMENTS = [
    {
        "doc_id": "manning-ir",
        "title": "Introduction to Information Retrieval",
        "authors": "Manning, C. D.; Raghavan, P.; Schütze, H.",
        "year": 2008,
        "doc_type": "libro_obligatorio",
        "filename": "manning-introduction-to-ir.pdf",
        "extraction": "text",
    },
    {
        "doc_id": "baeza-yates-ir",
        "title": "Modern Information Retrieval",
        "authors": "Baeza-Yates, R.; Ribeiro-Neto, B.",
        "year": 1999,
        "doc_type": "libro_obligatorio",
        "filename": "baeza-yates-modern-ir.pdf",
        "extraction": "ocr",
    },
    {
        "doc_id": "martinez-mendez-ir",
        "title": "Recuperación de Información: Modelos, Sistemas y Evaluación",
        "authors": "Martínez Méndez, F. J.",
        "year": 2004,
        "doc_type": "libro_adicional",
        "filename": "martinez-mendez-libro-adicional.pdf",
        "extraction": "text",
    },
    {
        "doc_id": "bordignon-tolosa-telematique",
        "title": "Recuperación de información: un área de investigación en crecimiento (Télématique)",
        "authors": "Bordignon, F. R.; Tolosa, G. H.",
        "year": 2010,
        "doc_type": "articulo_cientifico",
        "filename": "articulo1-redalyc-78460104.pdf",
        "extraction": "text",
    },
    {
        "doc_id": "bordignon-tolosa-ciencias-info",
        "title": "Recuperación de información: un área de investigación en crecimiento (Ciencias de la Información)",
        "authors": "Bordignon, F.; Tolosa Chacón, G.",
        "year": 2007,
        "doc_type": "articulo_cientifico",
        "filename": "articulo2-redalyc-181414865002.pdf",
        "extraction": "text",
    },
    {
        "doc_id": "encyclopedia-scientific-ir",
        "title": "Scientific Information Retrieval",
        "authors": "Encyclopedia.com",
        "year": 2024,
        "doc_type": "articulo_cientifico",
        "filename": "articulo3-encyclopedia-scientific-ir.html",
        "extraction": "html",
    },
]

CHUNK_SIZE_CHARS = 1200
CHUNK_OVERLAP_CHARS = 200

# Umbral de similitud (score de re-ranking) por debajo del cual se considera
# que no hay evidencia suficiente en el corpus (Requerimiento 6 del examen).
# Calibrado empíricamente: coincidencias buenas dan rerank ~4-8.6, coincidencias
# realmente ajenas dan rerank negativo (-7 a -11), y casos "límite" (evidencia
# parcialmente relacionada pero que no responde la pregunta real) dan ~1-2.
# 2.0 separa bien ambos casos según las pruebas realizadas.
INSUFFICIENT_EVIDENCE_THRESHOLD = 2.0
