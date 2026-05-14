rag-ingestion-app
==================

This is a Python application that ingests PDF files from a specified folder, extracts their text content, generates embeddings using an OpenAI-compatible API, and stores them in a PostgreSQL database with pgvector support.

## Prerequisites

- Python 3.14+
- PostgreSQL with pgvector extension (already set up in the db folder)
- LM Studio with a local embedding model loaded, or another OpenAI-compatible embedding API

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start LM Studio and enable the local OpenAI-compatible server. By default the app uses:
   ```text
   http://localhost:1234/v1
   ```

   If your loaded embedding model has a different name, set it before ingestion:
   ```powershell
   $env:EMBEDDING_MODEL="your-embedding-model-name"
   ```

3. Ensure the PostgreSQL database is running (use docker-compose in the db folder).

## Usage

Run the application with the path to the folder containing PDF files:

```bash
python main.py /path/to/pdf/folder
```

The app will process all PDF files in the folder (recursively), extract text, generate local embeddings, and store them in the `documents` table.

## Database Schema

The app uses the following table:

```sql
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_embedding_hnsw
ON documents
USING hnsw (embedding vector_cosine_ops);
```

## Notes

- Text longer than `EMBEDDING_MAX_CHARS` will be truncated before embedding. The default is 12,000 characters.
- Each PDF becomes one document entry in the database.
- The ingestion app and service app must use the same `EMBEDDING_MODEL`.
- The default LM Studio embedding model returns 768 dimensions. If you switch embedding models, clear and re-ingest with one model consistently.
- If PostgreSQL says `expected 1536 dimensions, not 768` while the column is `public.vector`, the HNSW index and/or existing rows were created from 1536-dimension embeddings. To use the current 768-dimension model, drop the index, clear the rows, re-ingest, then recreate the index:
  ```sql
  DROP INDEX IF EXISTS idx_embedding_hnsw;
  TRUNCATE documents;
  ```

  After ingestion finishes:

  ```sql
  CREATE INDEX idx_embedding_hnsw ON documents USING hnsw (embedding vector_cosine_ops);
  ```
