from rag_engine.vector import build_index, semantic_rank


def test_persistent_semantic_index(tmp_path):
    path = tmp_path / "document.npz"
    build_index(path, [("leave", "Employees receive 20 days of annual leave."), ("security", "All staff must complete cybersecurity training.")])
    assert semantic_rank(path, "How many days of leave do employees receive?", 1) == ["leave"]
