"""Persistent, document-scoped cosine index with real local ONNX embeddings."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def model():
    from fastembed import TextEmbedding
    return TextEmbedding(model_name=MODEL)


def embed(texts: list[str]) -> np.ndarray:
    vectors = np.asarray(list(model().embed(texts, batch_size=16)), dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.maximum(norms, 1e-12)


def _children(text: str, size: int = 150) -> list[str]:
    words = text.split()
    initial = [" ".join(words[start:start + size]) for start in range(0, len(words), size)] or [text]
    result: list[str] = []
    pending = list(reversed(initial))
    while pending:
        passage = pending.pop()
        if model().token_count(passage) <= 480:
            result.append(passage)
            continue
        pieces = passage.split()
        if len(pieces) > 1:
            middle = len(pieces) // 2
            pending.extend([" ".join(pieces[middle:]), " ".join(pieces[:middle])])
        else:
            midpoint = len(passage) // 2
            if midpoint == 0:
                raise ValueError("Unable to split oversized embedding input")
            pending.extend([passage[midpoint:], passage[:midpoint]])
    return result


def build_index(path: Path, chunks: list[tuple[str, str]]) -> None:
    """Embed child passages, then pool to one vector per 500-word parent."""
    child_texts: list[str] = []
    positions: list[tuple[int, int]] = []
    for _, text in chunks:
        start = len(child_texts)
        child_texts.extend(_children(text))
        positions.append((start, len(child_texts)))
    child_vectors = embed(child_texts)
    vectors = np.stack([child_vectors[start:end].mean(axis=0) for start, end in positions])
    vectors /= np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.parent.chmod(0o700)
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as stream:
        np.savez_compressed(stream, ids=np.asarray([item[0] for item in chunks]), vectors=vectors, model=np.asarray(MODEL))
    temporary.chmod(0o600)
    temporary.replace(path)


def semantic_rank(path: Path, question: str, limit: int = 30) -> list[str]:
    if not path.exists():
        raise FileNotFoundError("Document vector index is unavailable")
    with np.load(path, allow_pickle=False) as index:
        if str(index["model"]) != MODEL:
            raise ValueError("Index embedding model does not match the active model")
        ids, vectors = index["ids"], index["vectors"]
    if not len(ids):
        return []
    similarities = vectors @ embed([question])[0]
    return [str(ids[i]) for i in np.argsort(-similarities)[:limit]]
