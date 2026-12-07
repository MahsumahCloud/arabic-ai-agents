"""Lesson 07: turning text into vectors.

Two embedders with the same interface, embed(texts, kind) -> list of vectors:

  HashingEmbedder   local, free, offline, deterministic. It hashes letter
                    trigrams of each normalized word into a fixed number of
                    slots. It catches word FORMS («يحجز» and «حجز» share
                    trigrams) but NOT synonyms («الرسوم» and «التكلفة» share
                    nothing). It exists so you can read every line of what a
                    vector is, and so the tests run with no key.

  VoyageEmbedder    a real embedding model. Anthropic does not offer its own
                    embedding model; its docs name Voyage AI as one provider.
                    Needs `pip install voyageai` and VOYAGE_API_KEY. Imported
                    only when you ask for it.

CachedEmbedder wraps either one and stores vectors on disk by text hash, so a
document is embedded once, not on every run: that is what makes the memory
"long-term" and cheap.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "03"))
from corpus import query_terms  # noqa: E402  (lesson 03's Arabic normalizer, reused)

Vector = list[float]


def _slot(feature: str, dims: int) -> tuple[int, float]:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    number = int.from_bytes(digest, "big")
    sign = 1.0 if number & 1 else -1.0   # a sign bit spreads collisions out instead of piling them up
    return (number >> 1) % dims, sign


def normalize_vector(vector: Vector) -> Vector:
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector] if length else vector


def cosine(a: Vector, b: Vector) -> float:
    """For unit-length vectors, cosine similarity is just the dot product."""
    if len(a) != len(b):
        raise ValueError(f"vectors differ in length: {len(a)} vs {len(b)}")
    return sum(x * y for x, y in zip(a, b))


class HashingEmbedder:
    name = "hashing-trigrams-512"

    def __init__(self, dims: int = 512):
        self.dims = dims

    def _one(self, text: str) -> Vector:
        vector = [0.0] * self.dims
        for word in query_terms(text):
            padded = f"#{word}#"
            features = [padded[i:i + 3] for i in range(len(padded) - 2)] + [f"w:{word}"]
            for feature in features:
                index, sign = _slot(feature, self.dims)
                vector[index] += sign
        return normalize_vector(vector)

    def embed(self, texts: list[str], kind: str = "document") -> list[Vector]:
        return [self._one(text) for text in texts]


class VoyageEmbedder:
    """A real embedding model through the official `voyageai` package (not used by the tests)."""

    def __init__(self, model: str = "voyage-4"):
        try:
            import voyageai  # imported here, so the rest of the lesson never needs it
        except ImportError as error:
            raise RuntimeError("VoyageEmbedder needs: pip install voyageai, and VOYAGE_API_KEY") from error
        self.client = voyageai.Client()   # reads VOYAGE_API_KEY from the environment
        self.model = model
        self.name = f"voyage:{model}"

    def embed(self, texts: list[str], kind: str = "document") -> list[Vector]:
        # input_type tells the model whether this is a question or a passage.
        return self.client.embed(texts, model=self.model, input_type=kind).embeddings


class CachedEmbedder:
    """Remember every vector by (embedder name, text hash). Only new or changed text is embedded."""

    def __init__(self, inner, path: Path):
        self.inner = inner
        self.name = inner.name
        self.path = Path(path)
        self.cache: dict[str, Vector] = {}
        if self.path.exists():
            self.cache = json.loads(self.path.read_text(encoding="utf-8"))
        self.misses = 0

    def _key(self, text: str, kind: str) -> str:
        return hashlib.sha256(f"{self.name}\0{kind}\0{text}".encode("utf-8")).hexdigest()

    def embed(self, texts: list[str], kind: str = "document") -> list[Vector]:
        missing = [t for t in dict.fromkeys(texts) if self._key(t, kind) not in self.cache]
        if missing:
            self.misses += len(missing)
            for text, vector in zip(missing, self.inner.embed(missing, kind)):
                self.cache[self._key(text, kind)] = vector
            self._save()
        return [self.cache[self._key(t, kind)] for t in texts]

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.cache), encoding="utf-8")
        os.replace(tmp, self.path)  # atomic: a crash never leaves half a file
