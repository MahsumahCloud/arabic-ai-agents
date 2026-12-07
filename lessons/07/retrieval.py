"""Lesson 07: find the right chunks for a question, three ways, and fit them in a budget.

  keyword  BM25: rare words that appear often in a short chunk score high
  vector   cosine similarity between the question's vector and each chunk's
  hybrid   both lists merged with Reciprocal Rank Fusion (RRF): a chunk that
           ranks well in either list rises, one that ranks well in both rises most

Then:
  pack_context       keep the best chunks that fit a character budget
  to_search_results  turn chunks into Claude `search_result` blocks, so the
                     answer can cite its sources natively
"""

from __future__ import annotations

import math
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "03"))
from chunking import KNOWLEDGE_DIR, Chunk, load_chunks  # noqa: E402
from corpus import query_terms  # noqa: E402
from embeddings import HashingEmbedder, cosine  # noqa: E402

RRF_K = 60  # the constant from the original RRF paper; it damps the weight of the very top ranks


class BM25:
    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(query_terms(text)) for text in texts]
        self.lengths = [sum(doc.values()) for doc in self.docs]
        self.average = (sum(self.lengths) / len(self.lengths)) if self.lengths else 0.0
        frequency = Counter(term for doc in self.docs for term in doc)
        n = len(self.docs)
        # Rare terms weigh more. The +1 keeps the weight positive for very common terms.
        self.idf = {term: math.log(1 + (n - df + 0.5) / (df + 0.5)) for term, df in frequency.items()}

    def scores(self, query: str) -> list[float]:
        terms = query_terms(query)
        out = []
        for doc, length in zip(self.docs, self.lengths):
            score = 0.0
            for term in terms:
                tf = doc.get(term, 0)
                if tf:
                    norm = 1 - self.b + self.b * length / (self.average or 1)
                    score += self.idf[term] * tf * (self.k1 + 1) / (tf + self.k1 * norm)
            out.append(score)
        return out


def rank(scores: list[float]) -> list[int]:
    """Indices of positive scores, best first; ties keep document order so results are stable."""
    return sorted((i for i, s in enumerate(scores) if s > 0), key=lambda i: (-scores[i], i))


def rrf(*rankings: list[int], k: int = RRF_K) -> list[tuple[int, float]]:
    fused: dict[int, float] = {}
    for ranking in rankings:
        for position, index in enumerate(ranking, start=1):
            fused[index] = fused.get(index, 0.0) + 1.0 / (k + position)
    return sorted(fused.items(), key=lambda item: (-item[1], item[0]))


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
    keyword_rank: int | None   # 1-based position in the keyword list, or None if it wasn't there
    vector_rank: int | None


class KnowledgeBase:
    def __init__(self, chunks: list[Chunk], embedder=None, min_similarity: float = 0.12):
        self.chunks = list(chunks)
        self.embedder = embedder or HashingEmbedder()
        self.min_similarity = min_similarity  # below this, a vector "match" is noise
        texts = [c.for_index() for c in self.chunks]
        self.bm25 = BM25(texts)
        self.vectors = self.embedder.embed(texts, "document") if texts else []

    @classmethod
    def from_directory(cls, directory: Path = KNOWLEDGE_DIR, extra: list[Chunk] | None = None, embedder=None):
        return cls(load_chunks(directory) + list(extra or []), embedder)

    def keyword_ranking(self, query: str) -> list[int]:
        return rank(self.bm25.scores(query))

    def vector_ranking(self, query: str) -> list[int]:
        if not self.chunks:
            return []
        q = self.embedder.embed([query], "query")[0]
        sims = [cosine(q, v) for v in self.vectors]
        return rank([s if s >= self.min_similarity else 0.0 for s in sims])

    def search(self, query: str, limit: int = 4, mode: str = "hybrid") -> list[Hit]:
        if mode not in ("hybrid", "keyword", "vector"):
            raise ValueError(f"unknown mode: {mode}")
        keyword = self.keyword_ranking(query) if mode != "vector" else []
        vector = self.vector_ranking(query) if mode != "keyword" else []
        k_pos = {index: p for p, index in enumerate(keyword, start=1)}
        v_pos = {index: p for p, index in enumerate(vector, start=1)}
        fused = rrf(*[r for r in (keyword, vector) if r])
        return [Hit(self.chunks[i], round(score, 5), k_pos.get(i), v_pos.get(i)) for i, score in fused[:limit]]


def pack_context(hits: list[Hit], budget_chars: int) -> list[Hit]:
    """Best first; skip a chunk that would overflow the budget, but keep trying smaller ones."""
    packed, used, seen = [], 0, set()
    for hit in hits:
        size = len(hit.chunk.text)
        if hit.chunk.id in seen or used + size > budget_chars:
            continue
        packed.append(hit)
        seen.add(hit.chunk.id)
        used += size
    return packed


def to_search_results(hits: list[Hit]) -> list[dict]:
    """Claude `search_result` blocks. Every block in a request must use the same citations setting."""
    return [
        {
            "type": "search_result",
            "source": hit.chunk.id,
            "title": hit.chunk.title or hit.chunk.doc,
            "content": [{"type": "text", "text": paragraph} for paragraph in hit.chunk.text.split("\n") if paragraph],
            "citations": {"enabled": True},
        }
        for hit in hits
    ]
