"""Small, inspectable provenance and grounding primitives.

The API deliberately refuses to answer if there is no verified evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
import re
from collections import Counter
from typing import Callable

REFUSAL = "Not found in document."
WORD = re.compile(r"\w+(?:[-']\w+)*", re.UNICODE)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")


@dataclass(frozen=True)
class Chunk:
    id: str
    document_id: str
    page: int
    text: str
    start: int
    end: int


def tokens(text: str) -> list[str]:
    return [item.lower() for item in WORD.findall(text)]


def chunk_page(document_id: str, page: int, text: str, target: int = 500, overlap: int = 70, token_counter: Callable[[str], int] | None = None) -> list[Chunk]:
    if target < 1 or overlap < 0 or overlap >= target:
        raise ValueError("invalid chunk configuration")
    # Character spans are taken from the original PDF text, never reconstructed.
    spans = [(match.start(), match.end()) for match in re.finditer(r"\S+", text)]
    result: list[Chunk] = []
    position = 0
    while position < len(spans):
        limit = min(position + target, len(spans))
        if token_counter is not None:
            low, high, best = position + 1, limit, position + 1
            while low <= high:
                middle = (low + high) // 2
                passage = text[spans[position][0]:spans[middle - 1][1]]
                if token_counter(passage) <= target:
                    best = middle
                    low = middle + 1
                else:
                    high = middle - 1
            limit = best
        if limit < len(spans):
            candidate = text[spans[position][0]:spans[limit - 1][1]]
            boundaries = [m.end() for m in SENTENCE.finditer(candidate)]
            if boundaries:
                cutoff = spans[position][0] + boundaries[-1]
                adjusted = position
                while adjusted < limit and spans[adjusted][1] <= cutoff:
                    adjusted += 1
                if adjusted > position + target // 2:
                    limit = adjusted
        start, end = spans[position][0], spans[limit - 1][1]
        value = text[start:end]
        digest = hashlib.sha256(f"{document_id}:{page}:{start}:{end}:{value}".encode()).hexdigest()
        result.append(Chunk(digest, document_id, page, value, start, end))
        if limit == len(spans):
            break
        position = max(position + 1, limit - overlap)
    return result


def lexical_rank(question: str, chunks: list[Chunk], limit: int = 8) -> list[Chunk]:
    """Transparent BM25-style lexical baseline; no model download required."""
    query = set(tokens(question))
    if not query:
        return []
    corpus = [Counter(tokens(chunk.text)) for chunk in chunks]
    avg_len = sum(map(lambda item: sum(item.values()), corpus)) / max(len(corpus), 1)
    document_frequency = Counter(term for counts in corpus for term in counts)
    scored = []
    for chunk, counts in zip(chunks, corpus):
        score = 0.0
        length = sum(counts.values())
        for term in query:
            frequency = counts[term]
            if frequency:
                idf = math.log(1 + (len(chunks) - document_frequency[term] + .5) / (document_frequency[term] + .5))
                score += idf * frequency * 2.2 / (frequency + 1.2 * (.25 + .75 * length / max(avg_len, 1)))
        if score:
            scored.append((score, chunk))
    return [chunk for _, chunk in sorted(scored, key=lambda item: (-item[0], item[1].id))[:limit]]


def reciprocal_rank_fusion(rankings: list[list[Chunk]], k: int = 60) -> list[Chunk]:
    scores: dict[str, float] = {}
    found: dict[str, Chunk] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, 1):
            scores[chunk.id] = scores.get(chunk.id, 0) + 1 / (k + rank)
            found[chunk.id] = chunk
    return [found[key] for key in sorted(scores, key=lambda key: (-scores[key], key))]


def verify_quote(chunk: Chunk, quote: str) -> bool:
    """Only whitespace may differ; punctuation and numbers remain exact."""
    normalize = lambda value: re.sub(r"\s+", " ", value).strip()
    return bool(quote.strip()) and normalize(quote) in normalize(chunk.text)


def verify_claim_terms(claim: str, quote: str) -> bool:
    """Conservative deterministic guard, not semantic entailment."""
    numbers = lambda value: set(re.findall(r"\b\d+(?:[.,]\d+)*%?\b", value))
    return numbers(claim).issubset(numbers(quote))
