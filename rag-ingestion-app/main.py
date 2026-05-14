#!/usr/bin/env python3
"""
RAG Ingestion App

This application ingests PDF files from a specified folder, extracts text content,
generates embeddings using an OpenAI-compatible API, and stores them in a
PostgreSQL database with pgvector support.
"""

import os
import sys
import argparse
import re
from pathlib import Path
from typing import List

from openai import OpenAI
from PyPDF2 import PdfReader
import psycopg2
from pgvector.psycopg2 import register_vector
import dotenv

# Load environment variables
dotenv.load_dotenv()

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'user': os.getenv('DB_USER', 'admin'),
    'password': os.getenv('DB_PASSWORD', 'admin'),
    'database': os.getenv('DB_NAME', 'ragdb')
}

# Embedding configuration. Defaults target LM Studio's OpenAI-compatible server.
EMBEDDING_BASE_URL = os.getenv('EMBEDDING_BASE_URL', 'http://localhost:1234/v1')
EMBEDDING_API_KEY = os.getenv('EMBEDDING_API_KEY', 'lm-studio')
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'text-embedding-nomic-embed-text-v1')
EMBEDDING_MAX_CHARS = int(os.getenv('EMBEDDING_MAX_CHARS', '12000'))

embedding_client = OpenAI(base_url=EMBEDDING_BASE_URL, api_key=EMBEDDING_API_KEY)


class EmbeddingDimensionMismatch(ValueError):
    pass


def get_embedding_column_dimensions(conn) -> int | None:
    """Return fixed pgvector dimensions for documents.embedding, or None if unconstrained."""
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


def get_existing_embedding_dimensions(conn) -> list[int]:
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


def validate_embedding_dimensions(conn, embedding: List[float]) -> None:
    expected_dimensions = get_embedding_column_dimensions(conn)
    actual_dimensions = len(embedding)

    if expected_dimensions is not None and expected_dimensions != actual_dimensions:
        raise EmbeddingDimensionMismatch(
            "Embedding dimension mismatch: "
            f"model '{EMBEDDING_MODEL}' returned {actual_dimensions} dimensions, "
            f"but documents.embedding expects {expected_dimensions}. "
            "Use the same embedding model that populated the table, or clear/recreate "
            f"the table for {actual_dimensions}-dimension embeddings and re-ingest."
        )

    existing_dimensions = get_existing_embedding_dimensions(conn)
    if existing_dimensions and existing_dimensions != [actual_dimensions]:
        existing = ", ".join(str(dimensions) for dimensions in existing_dimensions)
        raise EmbeddingDimensionMismatch(
            "Embedding dimension mismatch: "
            f"model '{EMBEDDING_MODEL}' returned {actual_dimensions} dimensions, "
            f"but existing documents contain {existing}-dimension embeddings. "
            "Use the same embedding model that populated the table, or clear/recreate "
            f"the table and index for {actual_dimensions}-dimension embeddings and re-ingest."
        )


def is_pgvector_dimension_error(error: Exception) -> bool:
    return "expected" in str(error) and "dimensions" in str(error)

def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract text content from a PDF file."""
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        print(f"Error extracting text from {pdf_path}: {e}")
        return ""

def generate_embedding(text: str) -> List[float]:
    """Generate embedding for text using the configured embedding endpoint."""
    if len(text) > EMBEDDING_MAX_CHARS:
        text = text[:EMBEDDING_MAX_CHARS]
        print(f"Warning: Text truncated to {EMBEDDING_MAX_CHARS} characters")

    try:
        response = embedding_client.embeddings.create(
            input=text,
            model=EMBEDDING_MODEL
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return []

def insert_document(conn, content: str, embedding: List[float]) -> bool:
    """Insert document into database."""
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO documents (content, embedding) VALUES (%s, %s)",
                (content, embedding)
            )
        conn.commit()
        return True
    except Exception as e:
        print(f"Error inserting document: {e}")
        if is_pgvector_dimension_error(e):
            print(
                "Hint: the documents table uses an HNSW index, and the existing "
                "index/data dimensions do not match the current embedding model. "
                "Drop the index, clear/retype the table for the current dimensions, "
                "recreate the index, then re-ingest."
            )
        conn.rollback()
        return False

def process_pdfs(folder_path: Path) -> None:
    """Process all PDF files in the folder recursively."""
    pdf_files = list(folder_path.rglob("*.pdf"))
    if not pdf_files:
        print(f"No PDF files found in {folder_path}")
        return

    print(f"Found {len(pdf_files)} PDF files")

    # Connect to database
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        register_vector(conn)
        print("Connected to database")
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return

    processed = 0
    errors = 0

    for pdf_file in pdf_files:
        print(f"Processing: {pdf_file}")

        # Extract text
        text = extract_text_from_pdf(pdf_file)
        if not text:
            errors += 1
            continue

        # Generate embedding
        embedding = generate_embedding(text)
        if not embedding:
            errors += 1
            continue

        try:
            validate_embedding_dimensions(conn, embedding)
        except EmbeddingDimensionMismatch as e:
            print(f"Error: {e}")
            errors += 1
            break

        # Insert into database
        if insert_document(conn, text, embedding):
            processed += 1
            print(f"Successfully processed: {pdf_file}")
        else:
            errors += 1

    conn.close()
    print(f"\nProcessing complete:")
    print(f"Successfully processed: {processed}")
    print(f"Errors: {errors}")

def main():
    

    folder_path = Path("./")
    if not folder_path.exists() or not folder_path.is_dir():
        print(f"Error: {folder_path} is not a valid directory")
        sys.exit(1)

    process_pdfs(folder_path)

if __name__ == "__main__":
    main()
