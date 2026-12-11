# Agent instructions

Work only in `/home/BYE/Nothing/Development/policy-contract-qa`. Preserve initial commit `bdcfa60`. Do not run Git write operations: no add, commit, push, branch, remote, or config changes. The user will commit manually.

Prioritize: real PDF ingestion; local FastEmbed vectors; hybrid retrieval; Gemini context-only generation; verified quotation and page; correct refusal; functional React UI; sourced public corpus; exactly 15 evaluated questions, ten answerable and five unanswerable. Never fabricate metrics. Keep `.env` and private data out of Git. Do not install local LLM runtimes or weights. Run pytest and frontend build after changes. Update PROGRESS.md with actual results. Bind localhost because authentication is deferred.

The sample FAQ fallback lives only in `rag_engine/sample_faq.json`, must match the selected document checksum, and must cite text verified against a stored chunk. Label its answers `verified_faq`. Keep the original RAG evaluation configured with `use_sample_faq: false`; never present FAQ coverage as a model accuracy improvement.
