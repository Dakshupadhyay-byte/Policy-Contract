import io

import fitz
from fastapi.testclient import TestClient


def test_pdf_lifecycle(tmp_path, monkeypatch):
    from app import main

    monkeypatch.setattr(main, "DATA", tmp_path)
    monkeypatch.setattr(main, "verified_answer", lambda question, evidence: {"answer": "Not found in document.", "status": "not_found", "citations": []})
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Employees receive 20 days of annual leave.")
    payload = pdf.tobytes()
    pdf.close()
    client = TestClient(main.app)
    uploaded = client.post("/api/v1/documents", files={"file": ("policy.pdf", io.BytesIO(payload), "application/pdf")})
    assert uploaded.status_code == 201
    identifier = uploaded.json()["id"]
    assert client.get("/api/v1/documents").json()[0]["id"] == identifier
    result = client.post("/api/v1/questions", json={"document_id": identifier, "question": "How much annual leave?"})
    assert result.json()["answer"] == "Not found in document."
    assert result.json()["evidence"][0]["page"] == 1
    assert client.get(f"/api/v1/documents/{identifier}/file").content == payload
    assert client.delete(f"/api/v1/documents/{identifier}").status_code == 204
    assert client.get("/api/v1/documents").json() == []


def test_document_scoped_retrieval(tmp_path, monkeypatch):
    from app import main

    monkeypatch.setattr(main, "DATA", tmp_path)
    observed = []
    def capture(question, evidence):
        observed.extend(evidence)
        return {"answer": "Not found in document.", "status": "not_found", "citations": []}
    monkeypatch.setattr(main, "verified_answer", capture)
    client = TestClient(main.app)
    ids = []
    for text in ["Employees receive twenty days of leave.", "The vendor must encrypt all files."]:
        pdf = fitz.open(); pdf.new_page().insert_text((72, 72), text)
        ids.append(client.post("/api/v1/documents", files={"file": ("a.pdf", pdf.tobytes(), "application/pdf")}).json()["id"])
        pdf.close()
    response = client.post("/api/v1/questions", json={"document_id": ids[0], "question": "What about leave?"})
    assert response.status_code == 200
    assert observed and all(item.document_id == ids[0] for item in observed)


def test_pdf_to_verified_answer_with_stubbed_cloud(tmp_path, monkeypatch):
    """Real PDF and embedding/index path; only the external model response is stubbed."""
    from app import main
    import rag_engine.generation as generation
    monkeypatch.setattr(main, "DATA", tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "test-only-key")
    class Response:
        def __init__(self, content): self.content = content
        def raise_for_status(self): pass
        def json(self): return {"candidates": [{"content": {"parts": [{"text": self.content}]}}]}
    def model_response(url, headers, json, timeout):
        question = json["contents"][0]["parts"][0]["text"]
        if "parking" in question:
            return Response('{"status":"not_found"}')
        return Response('{"status":"answered","answer":"20 days","chunk_id":"E1","quote":"20 days"}')
    monkeypatch.setattr(generation.httpx, "post", model_response)
    pdf = fitz.open(); pdf.new_page().insert_text((72, 72), "Employees receive 20 days of annual leave.")
    client = TestClient(main.app)
    document_id = client.post("/api/v1/documents", files={"file": ("leave.pdf", pdf.tobytes(), "application/pdf")}).json()["id"]
    pdf.close()
    answered = client.post("/api/v1/questions", json={"document_id": document_id, "question": "How much annual leave?"}).json()
    assert answered["answer"] == "20 days"
    assert answered["citations"][0]["quote"] == "20 days"
    assert answered["citations"][0]["page"] == 1
    assert answered["citations"][0]["document_name"] == "leave.pdf"
    refused = client.post("/api/v1/questions", json={"document_id": document_id, "question": "What is the parking fee?"}).json()
    assert refused["answer"] == "Not found in document."


def test_sample_faq_only_after_refusal(tmp_path, monkeypatch):
    from pathlib import Path
    from app import main

    monkeypatch.setattr(main, "DATA", tmp_path)
    monkeypatch.setattr(main, "verified_answer", lambda question, evidence: {"answer": "Not found in document.", "status": "not_found", "citations": []})
    pdf = Path(__file__).resolve().parent.parent / "data/sample_documents/mit-license.pdf"
    client = TestClient(main.app)
    document_id = client.post("/api/v1/documents", files={"file": (pdf.name, pdf.read_bytes(), "application/pdf")}).json()["id"]
    result = client.post("/api/v1/questions", json={"document_id": document_id, "question": "Does the MIT License provide a warranty?"}).json()
    assert result["source_type"] == "verified_faq"
    assert result["citations"][0]["page"] == 1
    original_rag = client.post("/api/v1/questions", json={"document_id": document_id, "question": "Does the MIT License provide a warranty?", "use_sample_faq": False}).json()
    assert original_rag["answer"] == "Not found in document."
    unavailable = client.post("/api/v1/questions", json={"document_id": document_id, "question": "What is the required monthly subscription fee?"}).json()
    assert unavailable["answer"] == "Not found in document."
