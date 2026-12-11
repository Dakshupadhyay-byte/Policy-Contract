# Progress — 2026-12-11

## Completed

- Moved the original repository to `/home/BYE/Nothing/Development/policy-contract-qa`; initial Git commit `bdcfa60` preserved. No subsequent Git write operations.
- Switched to uv-managed Python 3.12 and FastEmbed BGE small ONNX; no PyTorch or local LLM runtime.
- Removed project-only 1.1 GB GGUF download and the 236 MB llama-cpp-python source cache created by the failed install. The runtime did not install.
- Implemented real PDF ingestion, provenance-preserving overlapping parent chunks, child embeddings, persistent NumPy document indexes, document-scoped semantic and lexical retrieval, and reciprocal rank fusion.
- Added backend-only Gemini 3.5 Flash-Lite generation (default) and optional Groq GPT-OSS 20B adapter, structured output, exact quote validation, page derivation, numerical and lexical answer checks, and distinct inference errors. Gemini was tested live; the optional Groq adapter was tested only with a stub.
- Built a functional React/TypeScript three-panel workspace with upload, selection, deletion, chat, evidence, and PDF links.
- Acquired public Pima and Mozilla PDFs locally; generated an MIT license PDF. Froze ten answerable and five unanswerable questions with verified expected quotes/pages.

## Checks and measured results

- Pytest: 11 passed, 1 third-party deprecation warning. The PDF-to-answer integration test uses real PDF ingestion and embeddings but stubs the external Gemini response; it is not a real-model test.
- Frontend `npm run build`: passed.
- Headless Firefox rendered the live three-panel workspace; frontend and API are running on localhost.
- Retrieval after tokenizer-aware reingestion on ten answerable questions: semantic Recall@5 90%, lexical Recall@5 100%, hybrid Recall@5 90%; mean query latency 0.037 s. This supersedes the earlier whitespace-chunking result.
- The three public PDFs yielded 22 chunks; actual embedding-tokenizer counts range from 180 to 494 tokens per chunk.
- Final Gemini 3.5 Flash-Lite evaluation: 15/15 completed; answer accuracy 5/10 = 50%; correct refusal 4/5 = 80%; overall accuracy 9/15 = 60%; citation accuracy 5/6 = 83.3%; manually reviewed hallucination rate 1/15 = 6.67%. Five answerable questions were incorrectly declined. The unsupported answer was case 13 (monthly fee).
- Live Vite → FastAPI → Gemini smoke test returned an answer with an exact quote, correct Pima PDF page 1, and document name. A live unsupported parking question returned the required refusal.
- `bash start.sh` launched both services, and headless Firefox rendered the current workspace with sample questions.
- Added 20 checksum-scoped sample FAQ entries in one JSON file. Runtime checks each quotation against a stored chunk on the stated page. Live question “tell me employee type” returned `verified_faq`, the genuine Pima page 1 table quotation, and the correct document name. The original RAG evaluation excludes FAQ fallback.
- Final focused checks after FAQ integration: 14 tests passed; frontend build passed.

## Pending and limits

- Gemini key is present only in ignored `.env`; no key is committed. The live cloud-model test passed, but the measured 6.67% hallucination rate and 50% answer accuracy show the pipeline needs further retrieval and claim-support improvements before consequential use.
- Browser interaction testing has not yet been performed; frontend compilation passed.
- Synchronous ingestion, no OCR, no authentication, and limited semantic claim verification. Keep on localhost.
- Pima and Mozilla PDFs are excluded from Git pending redistribution review; URLs and acquisition details are in `SOURCES.md`.
