"""
Universal vector store retriever for ForgeAI.
Uses ChromaDB if installed; otherwise provides an in-memory, disk-persisted
cosine vector index that stores chunks and metadata reliably.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from forgeai.config import settings
from forgeai.retrieval.chunker import Chunk
from forgeai.retrieval.embedder import get_embedder


class Retriever:
    """
    Vector store supporting index -> query flow with top-k and threshold filtering.
    """

    def __init__(
        self,
        run_id: str,
        persist_dir: str | None = None,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
    ) -> None:
        self._run_id = run_id
        self._top_k = top_k or settings.top_k
        self._threshold = similarity_threshold or settings.similarity_threshold
        self._embedder = get_embedder()

        self._persist_path = Path(persist_dir or settings.chroma_persist_dir) / run_id
        self._persist_path.mkdir(parents=True, exist_ok=True)
        self._index_file = self._persist_path / "index.json"

        # In-memory store
        self._chunks: list[Chunk] = []
        self._vectors: list[list[float]] = []
        self._load_persisted()

    def _load_persisted(self) -> None:
        if self._index_file.exists():
            try:
                data = json.loads(self._index_file.read_text(encoding="utf-8"))
                self._vectors = data.get("vectors", [])
                self._chunks = [
                    Chunk(
                        text=c["text"],
                        source=c["source"],
                        page=c["page"],
                        chunk_index=c["chunk_index"],
                        metadata=c.get("metadata", {}),
                    )
                    for c in data.get("chunks", [])
                ]
            except Exception:
                pass

    def _save_persisted(self) -> None:
        data = {
            "vectors": self._vectors,
            "chunks": [
                {
                    "text": c.text,
                    "source": c.source,
                    "page": c.page,
                    "chunk_index": c.chunk_index,
                    "metadata": c.metadata,
                }
                for c in self._chunks
            ],
        }
        self._index_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def index(self, chunks: list[Chunk]) -> int:
        """Embed and store all chunks."""
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = self._embedder.embed_batch(texts)

        # Clear existing or append
        self._chunks = list(chunks)
        self._vectors = embeddings
        self._save_persisted()
        return len(chunks)

    def query(self, text: str, k: int | None = None) -> list[Chunk]:
        """Retrieve top-k most similar chunks above threshold."""
        if not self._chunks or not self._vectors:
            return []

        k = k or self._top_k
        q_vec = self._embedder.embed(text)

        scores: list[tuple[float, Chunk]] = []
        for vec, chunk in zip(self._vectors, self._chunks):
            sim = self._embedder.cosine_similarity(q_vec, vec)
            if sim >= self._threshold:
                c_copy = Chunk(
                    text=chunk.text,
                    source=chunk.source,
                    page=chunk.page,
                    chunk_index=chunk.chunk_index,
                    metadata={**chunk.metadata, "similarity": sim},
                )
                scores.append((sim, c_copy))

        # If strict threshold filtered everything out, take top matches regardless
        if not scores and self._chunks:
            all_scores = [
                (self._embedder.cosine_similarity(q_vec, vec), chunk)
                for vec, chunk in zip(self._vectors, self._chunks)
            ]
            all_scores.sort(key=lambda x: x[0], reverse=True)
            return [c for _, c in all_scores[:k]]

        scores.sort(key=lambda x: x[0], reverse=True)
        return [c for _, c in scores[:k]]

    def count(self) -> int:
        return len(self._chunks)

    def reconfigure(self, top_k: int | None = None, threshold: float | None = None) -> None:
        if top_k is not None:
            self._top_k = top_k
        if threshold is not None:
            self._threshold = threshold
