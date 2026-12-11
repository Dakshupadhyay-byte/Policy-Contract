"""Measure evidence recall independently of cloud generation."""
from __future__ import annotations

import json
from pathlib import Path
import re
import time

from app.main import DATA, database
from rag_engine.core import Chunk, lexical_rank, reciprocal_rank_fusion
from rag_engine.vector import semantic_rank

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "evaluation/questions.json").read_text())


def norm(value: str) -> str:
    return re.sub(r"\s+", " ", value).casefold().strip()


def run() -> None:
    results = []
    with database() as db:
        documents = {row["name"]: row["id"] for row in db.execute("SELECT id,name FROM documents")}
        for case in CASES:
            if not case["answerable"]:
                continue
            document_id = documents[case["document"]]
            rows = db.execute("SELECT * FROM chunks WHERE document_id=?", (document_id,)).fetchall()
            chunks = [Chunk(row["id"], document_id, row["page"], row["text"], row["start"], row["end"]) for row in rows]
            by_id = {item.id: item for item in chunks}
            start = time.perf_counter()
            semantic = [by_id[key] for key in semantic_rank(DATA / "index" / f"{document_id}.npz", case["question"]) if key in by_id]
            lexical = lexical_rank(case["question"], chunks, 30)
            fused = reciprocal_rank_fusion([semantic, lexical])
            latency = round(time.perf_counter() - start, 3)
            expected = lambda item: item.page == case["page"] and norm(case["quote"]) in norm(item.text)
            positions = {"semantic": next((i for i, item in enumerate(semantic, 1) if expected(item)), None), "lexical": next((i for i, item in enumerate(lexical, 1) if expected(item)), None), "hybrid": next((i for i, item in enumerate(fused, 1) if expected(item)), None)}
            results.append({"id": case["id"], "positions": positions, "latency_seconds": latency})
    summary = {method + "_recall_at_5": sum(item["positions"][method] is not None and item["positions"][method] <= 5 for item in results) / len(results) * 100 for method in ["semantic", "lexical", "hybrid"]}
    summary["mean_query_latency_seconds"] = round(sum(item["latency_seconds"] for item in results) / len(results), 3)
    (ROOT / "evaluation/retrieval-results.json").write_text(json.dumps({"summary": summary, "cases": results}, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    run()
