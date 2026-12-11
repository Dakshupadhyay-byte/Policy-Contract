# Policy and Contract Q&A

An **incomplete local development slice** of a citation-grounded document Q&A system. It currently ingests text PDFs, stores page-provenant chunks, retrieves lexical evidence, and returns a conservative refusal. It does **not** yet generate answers, run local embeddings, or satisfy the full project acceptance criteria.

## Run

```bash
uv sync --extra test
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the API explorer. Upload a PDF through `POST /api/v1/documents`, then use its ID with `POST /api/v1/questions`. Files and SQLite metadata are stored under `data/uploads` by default. This API is for a **single trusted local user only**; do not expose it to a network.

## Tests

```bash
uv run pytest
```

## Architecture and limits

`rag_engine/core.py` contains independent provenance, chunking, retrieval, and verification primitives. `app/main.py` is a temporary local API integration. The requested PostgreSQL, Qdrant, Redis, Celery, model inference, browser UI, authentication, formal evaluation, and benchmark corpus remain outstanding. See `PROGRESS.md`.
