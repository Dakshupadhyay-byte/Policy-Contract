"""Local development API. Multiuser deployment requires the planned auth layer."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sqlite3
import uuid

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from rag_engine.core import Chunk, REFUSAL, chunk_page, lexical_rank

DATA = Path(os.getenv("PCQA_DATA_DIR", "data/uploads")).resolve()
LIMIT = int(os.getenv("PCQA_MAX_UPLOAD_BYTES", "10485760"))
app = FastAPI(title="Policy and Contract Q&A", version="0.1.0")


def database() -> sqlite3.Connection:
    DATA.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATA / "metadata.db")
    connection.row_factory = sqlite3.Row
    connection.execute("CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL, pages INTEGER NOT NULL)")
    connection.execute("CREATE TABLE IF NOT EXISTS chunks (id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id), page INTEGER NOT NULL, text TEXT NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL)")
    return connection


class Question(BaseModel):
    document_id: str
    question: str = Field(min_length=3, max_length=1000)


@app.get("/api/v1/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/documents", status_code=201)
async def upload(file: UploadFile) -> dict[str, object]:
    content = await file.read(LIMIT + 1)
    if len(content) > LIMIT:
        raise HTTPException(413, "PDF exceeds configured upload limit")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(415, "A PDF file is required")
    try:
        import fitz
        pdf = fitz.open(stream=content, filetype="pdf")
        if pdf.page_count < 1 or pdf.page_count > 300:
            raise ValueError("unsupported page count")
        pages = [page.get_text() for page in pdf]
        pdf.close()
    except Exception as exc:
        raise HTTPException(422, "PDF could not be parsed") from exc
    checksum = hashlib.sha256(content).hexdigest()
    identifier = str(uuid.uuid4())
    with database() as db:
        existing = db.execute("SELECT id, name, pages FROM documents WHERE sha256=?", (checksum,)).fetchone()
        if existing:
            return dict(existing)
        name = Path(file.filename or "document.pdf").name[:200]
        destination = DATA / f"{identifier}.pdf"
        destination.write_bytes(content)
        try:
            db.execute("INSERT INTO documents VALUES (?,?,?,?)", (identifier, name, checksum, len(pages)))
            for page_number, text in enumerate(pages, 1):
                for chunk in chunk_page(identifier, page_number, text):
                    db.execute("INSERT INTO chunks VALUES (?,?,?,?,?,?)", (chunk.id, identifier, page_number, chunk.text, chunk.start, chunk.end))
        except Exception:
            destination.unlink(missing_ok=True)
            raise
    return {"id": identifier, "name": name, "pages": len(pages)}


@app.get("/api/v1/documents")
def documents() -> list[dict[str, object]]:
    with database() as db:
        return [dict(row) for row in db.execute("SELECT id, name, pages FROM documents ORDER BY rowid DESC")]


@app.get("/api/v1/documents/{document_id}/file")
def document_file(document_id: str) -> FileResponse:
    with database() as db:
        document = db.execute("SELECT name FROM documents WHERE id=?", (document_id,)).fetchone()
    if not document:
        raise HTTPException(404, "Document not found")
    return FileResponse(DATA / f"{document_id}.pdf", media_type="application/pdf", filename=document["name"])


@app.delete("/api/v1/documents/{document_id}", status_code=204)
def delete_document(document_id: str) -> None:
    with database() as db:
        db.execute("DELETE FROM chunks WHERE document_id=?", (document_id,))
        removed = db.execute("DELETE FROM documents WHERE id=?", (document_id,)).rowcount
    if not removed:
        raise HTTPException(404, "Document not found")
    (DATA / f"{document_id}.pdf").unlink(missing_ok=True)


@app.post("/api/v1/questions")
def answer(request: Question) -> dict[str, object]:
    with database() as db:
        exists = db.execute("SELECT 1 FROM documents WHERE id=?", (request.document_id,)).fetchone()
        if not exists:
            raise HTTPException(404, "Document not found")
        rows = db.execute("SELECT * FROM chunks WHERE document_id=?", (request.document_id,)).fetchall()
    chunks = [Chunk(row["id"], row["document_id"], row["page"], row["text"], row["start"], row["end"]) for row in rows]
    evidence = lexical_rank(request.question, chunks, 5)
    # Retrieval relevance alone cannot establish answer support. This endpoint
    # returns passages for human inspection and abstains from unsupported synthesis.
    return {"answer": REFUSAL, "status": "not_found", "evidence": [
        {"chunk_id": item.id, "page": item.page, "quote": item.text, "document_id": item.document_id}
        for item in evidence
    ]}
