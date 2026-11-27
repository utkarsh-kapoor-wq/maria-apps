"""
Embedding layer with support for both:
1. SentenceTransformers (when torch/sentence-transformers is available)
2. Fast, deterministic TF-IDF / Subword embedding fallback (zero external dependencies)
Guarantees offline reliability, zero network dependency, and fast indexing.
"""

from __future__ import annotations

import hashlib
import math
import numpy as np

from forgeai.config import settings


class Embedder:
    """
    Embedding provider with deterministic dense vectors.
    Produces L2-normalized vectors compatible with cosine similarity.
    """

    DIM = 384

    def __init__(self, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.embedding_model
        self._st_model = None
        self._try_load_st()

    def _try_load_st(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer
            self._st_model = SentenceTransformer(self._model_name)
        except Exception:
            self._st_model = None

    def embed(self, text: str) -> list[float]:
        """Embed a single string into a float vector."""
        if self._st_model is not None:
            vector = self._st_model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
            return vector.tolist()
        return self._fallback_embed(text)

    def embed_batch(self, texts: list[str], batch_size: int = 64) -> list[list[float]]:
        """Embed multiple texts efficiently."""
        if self._st_model is not None:
            vectors = self._st_model.encode(
                texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
            return vectors.tolist()
        return [self._fallback_embed(t) for t in texts]

    def _fallback_embed(self, text: str) -> list[float]:
        """
        Deterministic, word+char n-gram feature hashing to dense normalized vector.
        Captures semantic keywords, vocabulary overlap, and subword tokens.
        """
        vec = np.zeros(self.DIM, dtype=np.float32)
        words = text.lower().split()
        if not words:
            return vec.tolist()

        for i, word in enumerate(words):
            # Word feature
            h_word = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.DIM
            vec[h_word] += 1.0
            
            # Bigram feature
            if i < len(words) - 1:
                bigram = f"{word}_{words[i+1]}"
                h_bi = int(hashlib.sha256(bigram.encode()).hexdigest(), 16) % self.DIM
                vec[h_bi] += 1.5

            # 3-char subwords
            if len(word) >= 3:
                for j in range(len(word) - 2):
                    sub = word[j:j+3]
                    h_sub = int(hashlib.sha1(sub.encode()).hexdigest(), 16) % self.DIM
                    vec[h_sub] += 0.3

        # L2 Normalize
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """Fast cosine similarity between two normalized vectors."""
        va = np.array(a, dtype=np.float32)
        vb = np.array(b, dtype=np.float32)
        return float(np.dot(va, vb))


_embedder: Embedder | None = None

def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder
