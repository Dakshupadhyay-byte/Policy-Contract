import hashlib
from pathlib import Path

import fitz
import pytest

from rag_engine.core import Chunk
from rag_engine.faq import match_faq


ROOT = Path(__file__).resolve().parent.parent


def _source(name: str, page: int):
    path = ROOT / "data/sample_documents" / name
    with fitz.open(path) as pdf:
        text = pdf[page - 1].get_text()
    return hashlib.sha256(path.read_bytes()).hexdigest(), [Chunk("source", "document", page, text, 0, len(text))]


def test_short_employee_type_question_uses_real_page():
    path = ROOT / "data/sample_documents/pima-sick-leave.pdf"
    if not path.exists():
        pytest.skip("Third-party public PDF must be fetched separately")
    checksum, chunks = _source(path.name, 1)
    result = match_faq("tell me employee type", checksum, path.name, chunks)
    assert result and result["source_type"] == "verified_faq"
    assert result["citations"][0]["page"] == 1
    assert "Administrators" in result["citations"][0]["quote"]
    assert match_faq("tell me employee type", "wrong-checksum", path.name, chunks) is None


def test_license_faq_is_document_scoped():
    checksum, chunks = _source("mit-license.pdf", 1)
    result = match_faq("Does the MIT License provide a warranty?", checksum, "mit-license.pdf", chunks)
    assert result and "WITHOUT WARRANTY OF ANY KIND" in result["citations"][0]["quote"]
    assert match_faq("monthly subscription fee", checksum, "mit-license.pdf", chunks) is None
