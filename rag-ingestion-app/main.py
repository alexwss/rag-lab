#!/usr/bin/env python3
"""
RAG Ingestion App

This application ingests PDF files from a specified folder, extracts text content,
generates embeddings using OpenAI's API, and stores them in a PostgreSQL database
with pgvector support.
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List

import openai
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

# OpenAI configuration
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
if not OPENAI_API_KEY:
    print("Error: OPENAI_API_KEY environment variable not set")
    sys.exit(1)

openai.api_key = OPENAI_API_KEY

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
    """Generate embedding for text using OpenAI."""
    # Truncate text if too long (approximate token limit for text-embedding-ada-002)
    max_chars = 32000  # Roughly 8191 tokens
    if len(text) > max_chars:
        text = text[:max_chars]
        print(f"Warning: Text truncated to {max_chars} characters")

    try:
        response = openai.embeddings.create(
            input=text,
            model="text-embedding-ada-002"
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
    parser = argparse.ArgumentParser(description="Ingest PDF files into RAG database")
    parser.add_argument("folder", type=str, help="Path to folder containing PDF files")
    args = parser.parse_args()

    folder_path = Path(args.folder)
    if not folder_path.exists() or not folder_path.is_dir():
        print(f"Error: {folder_path} is not a valid directory")
        sys.exit(1)

    process_pdfs(folder_path)

if __name__ == "__main__":
    main()