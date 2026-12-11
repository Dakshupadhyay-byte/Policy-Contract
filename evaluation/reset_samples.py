"""Remove only locally ingested public benchmark documents for a clean reingest."""
from pathlib import Path

from fastapi.testclient import TestClient
from app.main import app

KNOWN = {"mit-license.pdf", "pima-sick-leave.pdf", "mozilla-privacy-policy.pdf"}
client = TestClient(app)
for item in client.get("/api/v1/documents").json():
    if item["name"] in KNOWN:
        response = client.delete(f"/api/v1/documents/{item['id']}")
        response.raise_for_status()
        print(f"Removed ingested sample {item['name']}")
