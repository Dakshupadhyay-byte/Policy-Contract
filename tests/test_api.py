import io

import fitz
from fastapi.testclient import TestClient


def test_pdf_lifecycle(tmp_path, monkeypatch):
    from app import main

    monkeypatch.setattr(main, "DATA", tmp_path)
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
