# rag-service-app

Small FastAPI service that exposes a RAG chat API and a simple HTML chat UI.

The service:

1. Receives a user question.
2. Generates an embedding with LM Studio's OpenAI-compatible local API.
3. Retrieves the closest rows from the `documents` table using pgvector.
4. Sends the retrieved document context to a local chat model through LM Studio.
5. Returns the answer and source document ids to the user.

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Start LM Studio, load an embedding model, load a chat model, and enable the local server.
LM Studio usually exposes the OpenAI-compatible API at:

```text
http://localhost:1234/v1
```

Set environment variables if your model names differ from the defaults:

```powershell
$env:DB_HOST="localhost"
$env:DB_PORT="5432"
$env:DB_USER="admin"
$env:DB_PASSWORD="admin"
$env:DB_NAME="ragdb"
$env:EMBEDDING_BASE_URL="http://localhost:1234/v1"
$env:EMBEDDING_API_KEY="lm-studio"
$env:EMBEDDING_MODEL="text-embedding-nomic-embed-text-v1"
$env:CHAT_BASE_URL="http://localhost:1234/v1"
$env:CHAT_API_KEY="lm-studio"
$env:CHAT_MODEL="local-model"
```

The `EMBEDDING_MODEL` must match the embedding model loaded in LM Studio. The
`CHAT_MODEL` must match the local chat model loaded in LM Studio.

Important: the ingestion app and service must use the same `EMBEDDING_MODEL`.
If you previously ingested documents with OpenAI embeddings, clear and re-ingest
the documents with the local embedding model before chatting.

The default LM Studio embedding model returns 768 dimensions. If PostgreSQL
reports `expected 1536 dimensions, not 768` while the column is `public.vector`,
the HNSW index and/or existing rows were created from 1536-dimension embeddings.
Drop the index, clear the rows, re-ingest with the current model, then recreate
the index:

```sql
DROP INDEX IF EXISTS idx_embedding_hnsw;
TRUNCATE documents;
```

After ingestion finishes:

```sql
CREATE INDEX idx_embedding_hnsw ON documents USING hnsw (embedding vector_cosine_ops);
```

## Run

From this folder:

```bash
uvicorn main:app --reload --port 8000
```

Then open:

```text
http://localhost:8000
```

## API

```http
POST /chat
Content-Type: application/json
```

```json
{
  "message": "What was the total amount of the latest bill?",
  "top_k": 4
}
```

Response:

```json
{
  "answer": "...",
  "sources": [
    {
      "id": 1,
      "content": "...",
      "distance": 0.12
    }
  ]
}
```
