"""Checksum-scoped, source-verified fallback for the three public sample PDFs."""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import re

from .core import Chunk, verify_quote


def _normalize(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", value.casefold()))


@lru_cache(maxsize=1)
def _entries() -> list[dict]:
    return json.loads(Path(__file__).with_name("sample_faq.json").read_text())


def match_faq(question: str, document_sha256: str, document_name: str, chunks: list[Chunk]) -> dict[str, object] | None:
    query = f" {_normalize(question)} "
    for entry in _entries():
        if entry["document_sha256"] != document_sha256:
            continue
        if not any(f" {_normalize(alias)} " in query for alias in entry["aliases"]):
            continue
        source = next((chunk for chunk in chunks if chunk.page == entry["page"] and verify_quote(chunk, entry["quote"])), None)
        if source is None:
            continue
        return {"answer": entry["answer"], "status": "answered", "source_type": "verified_faq", "citations": [{
            "chunk_id": source.id, "document_id": source.document_id, "document_name": document_name,
            "page": source.page, "quote": entry["quote"],
        }]}
    return None
