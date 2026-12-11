from rag_engine.core import Chunk
from rag_engine.generation import ProposedAnswer, verified_answer


def test_verified_answer_and_refusal(monkeypatch):
    import rag_engine.generation as generation
    passage = Chunk("a", "d", 2, "Employees receive 20 days of annual leave.", 0, 42)
    monkeypatch.setattr(generation, "gemini_generate", lambda question, evidence: ProposedAnswer(status="answered", answer="20 days of annual leave", chunk_id="a", quote="20 days of annual leave"))
    result = verified_answer("How much leave?", [passage])
    assert result["status"] == "answered" and result["citations"][0]["page"] == 2
    monkeypatch.setattr(generation, "gemini_generate", lambda question, evidence: ProposedAnswer(status="answered", answer="30 days", chunk_id="a", quote="20 days"))
    assert verified_answer("How much leave?", [passage])["answer"] == "Not found in document."
    monkeypatch.setattr(generation, "gemini_generate", lambda question, evidence: ProposedAnswer(status="answered", answer="No annual leave", chunk_id="a", quote="annual leave"))
    assert verified_answer("How much leave?", [passage])["answer"] == "Not found in document."


def test_gemini_payload_contains_only_selected_passages(monkeypatch):
    import rag_engine.generation as generation
    monkeypatch.setenv("GEMINI_API_KEY", "test-only-key")
    seen = {}
    class Response:
        def raise_for_status(self): pass
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": '{"status":"not_found"}'}]}}]}
    def post(url, headers, json, timeout):
        seen.update({"url": url, "headers": headers, "body": json})
        return Response()
    monkeypatch.setattr(generation.httpx, "post", post)
    passage = Chunk("a", "d", 2, "Employees receive 20 days of annual leave.", 0, 42)
    assert generation.gemini_generate("What is the parking fee?", [passage]).status == "not_found"
    assert "Employees receive" in seen["body"]["contents"][0]["parts"][0]["text"]
    assert "test-only-key" not in str(seen["body"])
    assert seen["headers"]["x-goog-api-key"] == "test-only-key"
    monkeypatch.setattr(generation, "gemini_generate", lambda question, evidence: ProposedAnswer(status="answered", answer="20 days", chunk_id="unretrieved", quote="20 days"))
    assert verified_answer("How much leave?", [passage])["answer"] == "Not found in document."


def test_provider_dispatch(monkeypatch):
    import rag_engine.generation as generation
    monkeypatch.setenv("PCQA_LLM_PROVIDER", "groq")
    monkeypatch.setattr(generation, "groq_generate", lambda question, evidence: ProposedAnswer(status="not_found"))
    assert generation.generate("Missing?", []).status == "not_found"
