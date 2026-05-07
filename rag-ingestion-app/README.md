rag-ingestion-app
==================

This is a Python application that ingests PDF files from a specified folder, extracts their text content, generates embeddings using OpenAI's API, and stores them in a PostgreSQL database with pgvector support.

## Prerequisites

- Python 3.14+
- PostgreSQL with pgvector extension (already set up in the db folder)
- OpenAI API key

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set your OpenAI API key:
   ```bash
   export OPENAI_API_KEY=your_api_key_here
   ```

3. Ensure the PostgreSQL database is running (use docker-compose in the db folder).

## Usage

Run the application with the path to the folder containing PDF files:

```bash
python main.py /path/to/pdf/folder
```

The app will process all PDF files in the folder (recursively), extract text, generate embeddings, and store them in the `documents` table.

## Database Schema

The app uses the following table:

```sql
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR(1536) NOT NULL
);
```

## Notes

- Text longer than ~32,000 characters will be truncated to fit within OpenAI's token limits.
- Each PDF becomes one document entry in the database.