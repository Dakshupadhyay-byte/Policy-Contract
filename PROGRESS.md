# Progress

## Completed

- Created isolated sibling repository directory.
- Inspected system resources and runtime availability.
- Implemented a local PDF upload and lexical evidence API.
- Implemented provenance-preserving chunking, rank fusion, quote validation, and tests.
- Generated `uv.lock` and added an API lifecycle test using a real PDF.

## Test results

- `python -m pytest -q -p no:cacheprovider`: 4 passed, 1 dependency deprecation warning (2026-12-11).

## Current limitations

- No frontend, local embeddings, vector database, LLM generation, asynchronous worker, authentication, or workspace isolation.
- The Q&A endpoint always abstains because claim support cannot yet be established.
- No public corpus or official 15-question evaluation; no hallucination-rate claim is possible.
- PDF parsing is synchronous and limited to text extraction. Scanned PDFs need OCR.
- Python 3.14 is installed. Docker daemon access, Podman initialization, pnpm, and Ollama are unavailable in this environment.

## Next steps

1. Add PostgreSQL migrations, authentication, workspaces, and durable ingestion jobs.
2. Add local embedding models, Qdrant indexing, hybrid search, and reranking.
3. Add Ollama generation and independent semantic claim verification.
4. Build the web interface and PDF navigation.
5. Acquire public PDFs, freeze 15 questions, execute variants, and report measured results.
