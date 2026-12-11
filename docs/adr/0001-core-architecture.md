# ADR 0001: Local application with cloud answer generation

Status: implemented for the academic demonstration.

## Context

The project must deliver real PDF ingestion, local embeddings, inspectable hybrid retrieval, source quotations, a working frontend, and a measured 15-question evaluation within a strict deadline. The machine has 15 GiB RAM and no preinstalled LLM runtime. The user explicitly chose cloud generation and prohibited large local LLM installs.

## Decision

Use one FastAPI process with PyMuPDF parsing, SQLite metadata, FastEmbed ONNX local embeddings, and a persistent NumPy index per document. Use React/TypeScript/Vite for the browser. Fuse local semantic and lexical rankings with reciprocal rank fusion. Send only the top selected passages to Gemini from the backend. Validate the returned structure, quote, chunk membership, page provenance, numeric values, and important answer words before release. Keep all services bound to localhost.

## Alternatives and consequences

PostgreSQL, Qdrant, Redis, Celery, and container orchestration would increase setup and operational cost without improving the mandatory deliverables under this deadline. A local LLM would require a large download and runtime. The selected architecture is easier to reproduce but has synchronous ingestion, no authentication, and limited semantic verification. Sensitive documents should not be uploaded because retrieved passages go to an external provider. A future production version needs authentication, durable background jobs, stronger claim entailment checks, and reviewed data retention.
