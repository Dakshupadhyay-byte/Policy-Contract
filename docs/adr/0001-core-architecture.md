# ADR 0001: Target architecture

Status: proposed; implementation is incremental.

## Context and decision

The system needs private, citation-grounded answers with reproducible evaluation. Use a modular monolith: Next.js, FastAPI, PostgreSQL for authoritative metadata and citations, Qdrant for vectors, and Redis/Celery for durable ingestion. Use local embeddings and inference. Fuse dense and lexical rankings with reciprocal rank fusion, rerank candidates, and verify every released claim against stored source text and physical page provenance.

## Alternatives and consequences

A single database is simpler but less suited to vector search. Synchronous ingestion is simpler but difficult to retry. Cloud inference reduces hardware requirements but introduces privacy concerns. The chosen approach requires cross-store reconciliation and a smaller model profile on this machine. Automated semantic verification remains fallible and requires independent evaluation. The current implementation covers only the local lexical slice.
