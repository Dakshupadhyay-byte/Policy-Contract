# Project context

Goal: a local-first, workspace-isolated, citation-grounded RAG system for policy and contract PDFs. Required response for missing evidence: `Not found in document.` Every released factual claim must be backed by an exact source quote and physical PDF page number. The intended production architecture is Next.js, FastAPI, PostgreSQL, Qdrant, Redis/Celery, local embeddings/reranking, and local Ollama, with deterministic retrieval, verification, and measured evaluation. The current implementation is an initial, single-user local slice and is not production-ready.
