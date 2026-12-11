"""Run the frozen 10-answerable / 5-unanswerable benchmark through the real API."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import time

from fastapi.testclient import TestClient
from dotenv import dotenv_values
from app.main import app
from rag_engine.vector import MODEL as EMBEDDING_MODEL

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "evaluation/questions.json").read_text())
assert len(CASES) == 15 and sum(case["answerable"] for case in CASES) == 10


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def main() -> None:
    client = TestClient(app)
    documents = {item["name"]: item["id"] for item in client.get("/api/v1/documents").json()}
    for name in {case["document"] for case in CASES}:
        if name not in documents:
            with (ROOT / "data/sample_documents" / name).open("rb") as stream:
                response = client.post("/api/v1/documents", files={"file": (name, stream, "application/pdf")})
            response.raise_for_status()
            documents[name] = response.json()["id"]
    results = []
    for case in CASES:
        start = time.perf_counter()
        for attempt in range(3):
            response = client.post("/api/v1/questions", json={"document_id": documents[case["document"]], "question": case["question"], "use_sample_faq": False})
            if response.status_code != 503 or "Set GEMINI_API_KEY" in str(response.json().get("detail")):
                break
            if attempt < 2:
                time.sleep(3)
        elapsed = round(time.perf_counter() - start, 3)
        if response.status_code != 200:
            results.append({**case, "actual_answer": None, "citations": [], "error": response.json().get("detail"), "latency_seconds": elapsed, "evaluated": False})
            if "Set GEMINI_API_KEY" not in str(results[-1]["error"]):
                time.sleep(float(os.getenv("PCQA_EVAL_DELAY_SECONDS", "4")))
            continue
        body = response.json()
        citations = body["citations"]
        answered = body["status"] == "answered"
        exact_citation = any(cite["page"] == case["page"] and normalize(case["quote"]) in normalize(cite["quote"]) for cite in citations) if case["answerable"] else False
        answer_match = normalize(case["expected"]) in normalize(body["answer"]) if case["answerable"] else not answered
        correct = (answered and answer_match and exact_citation) if case["answerable"] else not answered
        results.append({**case, "actual_answer": body["answer"], "citations": citations, "latency_seconds": elapsed, "evaluated": True, "correct": correct, "correct_citation": exact_citation, "incorrect_refusal": case["answerable"] and not answered, "unsupported_claim": answered and not citations})
        print(f"{case['id']:02d}: {'PASS' if correct else 'FAIL'} {elapsed}s {body['answer'][:100]}", flush=True)
        time.sleep(float(os.getenv("PCQA_EVAL_DELAY_SECONDS", "4")))
    completed = [item for item in results if item["evaluated"]]
    answerable = [item for item in completed if item["answerable"]]
    unanswerable = [item for item in completed if not item["answerable"]]
    substantive = [item for item in completed if item["actual_answer"] != "Not found in document."]
    metrics = {
        "evaluated": len(completed), "target": 15,
        "answer_accuracy": sum(item["correct"] for item in answerable) / len(answerable) * 100 if answerable else None,
        "correct_refusal_rate": sum(item["correct"] for item in unanswerable) / len(unanswerable) * 100 if unanswerable else None,
        "overall_accuracy": sum(item["correct"] for item in completed) / len(completed) * 100 if completed else None,
        "citation_accuracy": sum(item["correct_citation"] for item in substantive if item["answerable"]) / len(substantive) * 100 if substantive else None,
        "incorrect_refusals": sum(item["incorrect_refusal"] for item in completed) if completed else None,
        "unsupported_claims_detected": None,
        "hallucination_rate": None,
        "note": "Automated checks cannot establish semantic support. Review every substantive answer against its source before calculating hallucination rate.",
    }
    destination = ROOT / "evaluation"
    provider = os.getenv("PCQA_LLM_PROVIDER") or str(dotenv_values().get("PCQA_LLM_PROVIDER") or "gemini")
    model_key, default_model = ("GROQ_MODEL", "openai/gpt-oss-20b") if provider == "groq" else ("GEMINI_MODEL", "gemini-3.5-flash-lite")
    settings = {"embedding_model": EMBEDDING_MODEL, "generation_provider": provider, "generation_model": os.getenv(model_key) or str(dotenv_values().get(model_key) or default_model), "retrieval": "semantic + lexical RRF top 5", "dataset_version": "2026-12-11"}
    (destination / "results.json").write_text(json.dumps({"settings": settings, "metrics": metrics, "cases": results}, indent=2))
    lines = ["# Evaluation report", "", "15 frozen questions: 10 answerable, 5 unanswerable.", "", "| Metric | Measured value |", "|---|---:|"]
    lines += [f"| {key.replace('_', ' ').title()} | {value if value is not None else 'N/A'} |" for key, value in metrics.items() if key != "note"]
    lines += ["", metrics["note"], "", "## Per-question results", ""]
    lines += [f"- {item['id']}. {item['question']} — {'correct' if item.get('correct') else 'incorrect' if item['evaluated'] else 'not evaluated'}; answer: {item['actual_answer'] or item.get('error')}; page: {item['citations'][0]['page'] if item['citations'] else 'N/A'}" for item in results]
    (destination / "REPORT.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
