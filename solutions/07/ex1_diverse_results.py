"""Lesson 07, exercise 1: results that do not repeat each other (MMR).

Overlapping chunks and near-duplicate paragraphs can fill all four result
slots with the same idea. Maximal Marginal Relevance picks results one by
one: each pick is the candidate with the best balance between
  - relevance to the question, and
  - distance from what was already picked.

    score = λ · relevance − (1 − λ) · (highest similarity to a picked chunk)

λ = 1 is plain ranking; λ = 0 is pure variety. 0.7 leans on relevance.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lessons" / "07"))
from embeddings import cosine  # noqa: E402
from retrieval import Hit, KnowledgeBase  # noqa: E402


def diverse_search(kb: KnowledgeBase, query: str, limit: int = 4, lambda_: float = 0.7, pool: int = 10) -> list[Hit]:
    if not 0.0 <= lambda_ <= 1.0:
        raise ValueError("lambda_ must be between 0 and 1")
    candidates = kb.search(query, limit=pool)
    if not candidates:
        return []
    vector_of = {chunk.id: vector for chunk, vector in zip(kb.chunks, kb.vectors)}
    best = candidates[0].score
    relevance = {hit.chunk.id: hit.score / best for hit in candidates}  # 1.0 for the top hit

    picked: list[Hit] = []
    remaining = list(candidates)
    while remaining and len(picked) < limit:
        def mmr(hit: Hit) -> float:
            overlap = max((cosine(vector_of[hit.chunk.id], vector_of[p.chunk.id]) for p in picked), default=0.0)
            return lambda_ * relevance[hit.chunk.id] - (1 - lambda_) * overlap

        choice = max(remaining, key=mmr)  # max keeps the first on ties: rank order decides
        picked.append(choice)
        remaining.remove(choice)
    return picked
