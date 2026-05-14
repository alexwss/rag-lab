#!/usr/bin/env python3
"""
RAG Service App

Exposes a small chat API that retrieves relevant documents from PostgreSQL
using pgvector, sends the retrieved context to an OpenAI-compatible chat API,
and returns the answer.
"""

import os
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import dotenv
import psycopg2
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pgvector.psycopg2 import register_vector
from pydantic import BaseModel, Field


dotenv.load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "user": os.getenv("DB_USER", "admin"),
    "password": os.getenv("DB_PASSWORD", "admin"),
    "database": os.getenv("DB_NAME", "ragdb"),
}

EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL", "http://localhost:1234/v1")
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", "lm-studio")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-nomic-embed-text-v1")
CHAT_BASE_URL = os.getenv("CHAT_BASE_URL", "http://localhost:1234/v1")
CHAT_API_KEY = os.getenv("CHAT_API_KEY", "lm-studio")
CHAT_MODEL = os.getenv("CHAT_MODEL", "local-model")
MAX_CONTEXT_CHARS = int(os.getenv("MAX_CONTEXT_CHARS", "12000"))
DEFAULT_TOP_K = int(os.getenv("RAG_TOP_K", "4"))

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="RAG Chat Service")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=10)


class SourceDocument(BaseModel):
    id: int
    content: str
    distance: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceDocument]


@contextmanager
def db_connection() -> Iterator[Any]:
    conn = psycopg2.connect(**DB_CONFIG)
    register_vector(conn)
    try:
        yield conn
    finally:
        conn.close()


def embedding_client() -> OpenAI:
    return OpenAI(base_url=EMBEDDING_BASE_URL, api_key=EMBEDDING_API_KEY)


def chat_client() -> OpenAI:
    return OpenAI(base_url=CHAT_BASE_URL, api_key=CHAT_API_KEY)


def get_embedding_column_dimensions(conn: Any) -> int | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT format_type(a.atttypid, a.atttypmod)
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relname = 'documents'
              AND a.attname = 'embedding'
              AND NOT a.attisdropped
              AND n.nspname = ANY (current_schemas(false))
            ORDER BY array_position(current_schemas(false), n.nspname)
            LIMIT 1
            """
        )
        row = cur.fetchone()

    if not row:
        return None

    match = re.fullmatch(r"vector\((\d+)\)", row[0])
    return int(match.group(1)) if match else None


def get_existing_embedding_dimensions(conn: Any) -> list[int]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT vector_dims(embedding)
            FROM documents
            WHERE embedding IS NOT NULL
            ORDER BY 1
            """
        )
        return [row[0] for row in cur.fetchall()]


def validate_embedding_dimensions(conn: Any, embedding: list[float]) -> None:
    expected_dimensions = get_embedding_column_dimensions(conn)
    actual_dimensions = len(embedding)

    if expected_dimensions is not None and expected_dimensions != actual_dimensions:
        raise HTTPException(
            status_code=503,
            detail=(
                "Embedding dimension mismatch: "
                f"model '{EMBEDDING_MODEL}' returned {actual_dimensions} dimensions, "
                f"but documents.embedding expects {expected_dimensions}. "
                "Use the same embedding model used for ingestion, or clear/recreate "
                f"the table for {actual_dimensions}-dimension embeddings and re-ingest."
            ),
        )

    existing_dimensions = get_existing_embedding_dimensions(conn)
    if existing_dimensions and existing_dimensions != [actual_dimensions]:
        existing = ", ".join(str(dimensions) for dimensions in existing_dimensions)
        raise HTTPException(
            status_code=503,
            detail=(
                "Embedding dimension mismatch: "
                f"model '{EMBEDDING_MODEL}' returned {actual_dimensions} dimensions, "
                f"but existing documents contain {existing}-dimension embeddings. "
                "Use the same embedding model used for ingestion, or clear/recreate "
                f"the table and index for {actual_dimensions}-dimension embeddings and re-ingest."
            ),
        )


def generate_embedding(text: str) -> list[float]:
    try:
        response = embedding_client().embeddings.create(input=text, model=EMBEDDING_MODEL)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to generate embedding: {exc}") from exc

    return response.data[0].embedding


def retrieve_documents(query_embedding: list[float], top_k: int) -> list[SourceDocument]:
    sql = """
        SELECT id, content, embedding <=> %s::vector AS distance
        FROM documents
        ORDER BY embedding <=> %s::vector
        LIMIT %s
    """

    try:
        with db_connection() as conn:
            validate_embedding_dimensions(conn, query_embedding)
            with conn.cursor() as cur:
                cur.execute(sql, (query_embedding, query_embedding, top_k))
                rows = cur.fetchall()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Failed to retrieve documents: {exc}") from exc

    return [
        SourceDocument(id=row[0], content=row[1], distance=float(row[2]))
        for row in rows
    ]


def build_context(documents: list[SourceDocument]) -> str:
    parts: list[str] = []
    remaining = MAX_CONTEXT_CHARS

    for document in documents:
        header = f"[Document {document.id}]\n"
        available = remaining - len(header)
        if available <= 0:
            break

        content = document.content[:available]
        parts.append(f"{header}{content}")
        remaining -= len(header) + len(content)

    return "\n\n---\n\n".join(parts)


def answer_with_model(question: str, documents: list[SourceDocument]) -> str:
    context = build_context(documents)
    if not context:
        return "I could not find any ingested documents to answer from yet."

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant for questions about ingested energy bill documents. "
                "Answer using only the provided context. If the context is not enough, say what is missing."
            ),
        },
        {
            "role": "user",
            "content": f"Context:\n{context}\n\nQuestion:\n{question}",
        },
    ]

    try:
        response = chat_client().chat.completions.create(
            model=CHAT_MODEL,
            messages=messages,
            temperature=0.2,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to call chat model: {exc}") from exc

    answer = response.choices[0].message.content
    return answer or "I could not generate an answer."


@app.get("/")
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    query_embedding = generate_embedding(request.message)
    documents = retrieve_documents(query_embedding, request.top_k)
    answer = answer_with_model(request.message, documents)
    return ChatResponse(answer=answer, sources=documents)
