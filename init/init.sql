CREATE EXTENSION IF NOT EXISTS vector;
--
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR(1536) NOT NULL
);
--
CREATE INDEX IF NOT EXISTS idx_embedding_hnsw
ON documents
USING hnsw (embedding vector_cosine_ops);