# Policy and Contract Q&A

A citation-grounded PDF Q&A application for HR, legal, and compliance questions. It extracts physical PDF pages, creates approximately 500-token overlapping passages, embeds smaller children locally, combines semantic and lexical retrieval, and asks Gemini to answer using selected evidence only. Exact quotation and page checks guard released answers. Missing evidence must yield `Not found in document.` This is an academic demonstration, not legal advice.

**Privacy:** The backend sends selected retrieved passages to Google Gemini, never the entire PDF. Do not upload confidential documents unless this processing is acceptable. There is no authentication; bind localhost only.

## Stack and architecture

- React 19, TypeScript, Vite 7, Lucide icons, responsive custom CSS.
- FastAPI, Pydantic, PyMuPDF, SQLite, uv-managed Python 3.12.
- FastEmbed ONNX `BAAI/bge-small-en-v1.5`, local CPU vectors, persistent NumPy index per document.
- BM25-style lexical ranking, reciprocal rank fusion, five evidence passages.
- Backend-only Gemini `gemini-3.5-flash-lite` generation by default; optional Groq `openai/gpt-oss-20b` adapter. Provider and models are configurable through `.env`.

```mermaid
flowchart LR
 UI[React workspace] --> API[FastAPI]
 API --> PDF[PDF pages] --> CH[Overlapping parent chunks] --> EMB[Local child embeddings] --> IDX[Persistent vectors]
 API --> SEM[Semantic search]
 API --> LEX[Lexical search]
 IDX --> SEM
 SEM --> RRF[Rank fusion]
 LEX --> RRF
 RRF --> GEM[Gemini: selected passages]
 GEM --> VER[Quote and claim checks] --> UI
```

The PDF and extracted text are authoritative for citations. The model cannot assign page numbers. Deletion removes the local PDF, metadata, chunks, and index.

For the three pinned public sample PDFs, `rag_engine/sample_faq.json` supplies a **Verified sample FAQ** fallback when the AI declines a matching question. Each entry is tied to the original PDF checksum and is released only when its exact quote is found in an indexed chunk on the stated page. Informal questions such as “tell me employee type” are supported. Other PDFs continue through the regular RAG pipeline. The original RAG evaluation sends `use_sample_faq: false`, so FAQ answers do not inflate its reported accuracy.

## Install and run

From `/home/BYE/Nothing/Development/policy-contract-qa`:

```bash
uv python install 3.12
uv sync --extra test --python 3.12
cp .env.example .env
cd web && npm ci && cd ..
```

Create a Gemini key in [Google AI Studio](https://aistudio.google.com/apikey), then set `GEMINI_API_KEY=...` in `.env`. The [Gemini 3.5 Flash-Lite model page](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) lists structured output support; [pricing](https://ai.google.dev/gemini-api/docs/pricing) lists a free tier. Access and quotas depend on your account and region. Alternatively, set `PCQA_LLM_PROVIDER=groq` and `GROQ_API_KEY=...` from [Groq Console](https://console.groq.com/keys); its [model list](https://console.groq.com/docs/models) includes `openai/gpt-oss-20b`. Without a key for the selected provider, ingestion and retrieval work, while answer generation reports HTTP 503. The first document upload downloads a small local embedding model. No local LLM is needed.

Start both services with one command:

```bash
bash start.sh
```

Or start them separately. Backend terminal:

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend terminal:

```bash
cd web
npm run dev -- --host 127.0.0.1
```

Frontend: `http://127.0.0.1:5173`. API explorer: `http://127.0.0.1:8000/docs`. Upload a text PDF, select it, ask a question, and inspect source passages. Scanned PDFs need OCR, which is not implemented.

## Public corpus and evaluation

The frozen dataset at `evaluation/questions.json` has 10 answerable and 5 unanswerable questions. Source URLs and versions are in `data/sample_documents/SOURCES.md`. Run `uv run python data/sample_documents/create_mit_pdf.py` and `uv run python data/sample_documents/fetch.py` to prepare the corpus. The fetch script checks pinned SHA-256 checksums. The two downloaded PDFs are excluded from Git pending redistribution review.

```bash
uv run python -m evaluation.retrieval
uv run python -m evaluation.run
uv run pytest -q
cd web && npm run build
```

The answer run writes actual responses to `evaluation/results.json` and `evaluation/REPORT.md`. Operational errors are not scored as refusals. Automated correctness checks use expected quotes, pages, and answer phrases; manual source review is needed for semantic support and final hallucination judgments.

Final Gemini run: **15/15 questions evaluated**, answer accuracy **50% (5/10)**, correct refusal **80% (4/5)**, overall accuracy **60% (9/15)**, citation accuracy **83.3% (5/6 substantive answers)**, and manually reviewed hallucination rate **6.67% (1/15)**. The unsupported answer was case 13: a license grant “free of charge” did not establish a monthly subscription fee. Five answerable questions were incorrectly refused. See `evaluation/REPORT.md` for each response. Retrieval Recall@5 on ten answerable questions: semantic **90%**, lexical **100%**, hybrid **90%**, mean latency **0.037 s**.

## Limitations and future work

Ingestion is synchronous. Parent chunks use the embedding model's tokenizer to target approximately 500 tokens, with a 70-word overlap; short child passages stay within the embedding input limit. Quote, number, and term checks are conservative but do not establish full semantic entailment. There is no authentication, OCR, reranker, or production deployment infrastructure. Review consequential answers against the original PDF.
