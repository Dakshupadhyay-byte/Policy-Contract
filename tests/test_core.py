from rag_engine.core import chunk_page, lexical_rank, reciprocal_rank_fusion, verify_quote, verify_claim_terms


def test_chunk_provenance_and_overlap():
    source = " ".join(f"word{i}" for i in range(31))
    chunks = chunk_page("document", 2, source, target=10, overlap=2)
    assert len(chunks) > 1
    assert all(source[chunk.start:chunk.end] == chunk.text for chunk in chunks)
    assert chunks[0].text.split()[-2:] == chunks[1].text.split()[:2]


def test_token_counter_limits_parent_chunks():
    source = " ".join(f"word{i}" for i in range(30))
    chunks = chunk_page("document", 1, source, target=10, overlap=2, token_counter=lambda text: len(text.split()) * 2)
    assert all(len(chunk.text.split()) <= 5 for chunk in chunks)
    assert all(source[chunk.start:chunk.end] == chunk.text for chunk in chunks)


def test_retrieval_and_fusion():
    chunks = chunk_page("document", 1, "Employees receive 20 days annual leave. Security training is mandatory.", 7, 1)
    ranked = lexical_rank("annual leave days", chunks)
    assert ranked and "leave" in ranked[0].text
    assert reciprocal_rank_fusion([ranked, ranked])[0] == ranked[0]


def test_quote_and_number_checks():
    chunk = chunk_page("doc", 1, "Annual leave is 20 days.")[0]
    assert verify_quote(chunk, "Annual   leave is 20 days.")
    assert not verify_quote(chunk, "Annual leave is 30 days.")
    assert not verify_claim_terms("Leave is 30 days", chunk.text)
