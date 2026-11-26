"""
Local embedding layer using sentence-transformers.
Deterministic: same text always produces same vector.
No API key required.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from forgeai.config import settings


class Embedder:
    """
    Wraps sentence-transformers for local, offline embedding.
    Uses a module-level singleton to avoid reloading the model.
    """

    def __init__(self, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.embedding_model
        self._model: SentenceTransformer | None = None

    def _load(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self._model_name)
        return self._model

    def embed(self, text: str) -> list[float]:
        """Embed a single string into a float vector."""
        model = self._load()
        vector = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
        return vector.tolist()

    def embed_batch(self, texts: list[str], batch_size: int = 64) -> list[list[float]]:
        """Embed multiple texts efficiently."""
        model = self._load()
        vectors = model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 50,
        )
        return vectors.tolist()

    def cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """Fast cosine similarity between two normalized vectors."""
        va = np.array(a)
        vb = np.array(b)
        return float(np.dot(va, vb))  # already normalized


# Singleton — shared across retrieval sessions
_embedder: Embedder | None = None


def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder
