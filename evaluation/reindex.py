"""Rebuild local vector files from authoritative SQLite chunks."""
from app.main import DATA, database
from rag_engine.vector import build_index

with database() as db:
    for row in db.execute("SELECT id,name FROM documents"):
        chunks = [(item["id"], item["text"]) for item in db.execute("SELECT id,text FROM chunks WHERE document_id=? ORDER BY page,start", (row["id"],))]
        build_index(DATA / "index" / f"{row['id']}.npz", chunks)
        print(f"Indexed {row['name']} ({len(chunks)} chunks)")
