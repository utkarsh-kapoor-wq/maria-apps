"""
ChromaDB-backed retriever.
Each agent run gets its own isolated collection keyed by run_id.
Supports index → query flow with configurable top-k and similarity threshold.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from forgeai.config import settings
from forgeai.retrieval.chunker import Chunk
from forgeai.retrieval.embedder import get_embedder


class Retriever:
    """
    Vector store backed by ChromaDB.

    Usage:
        retriever = Retriever(run_id="hr_agent_v1")
        retriever.index(chunks)
        results = retriever.query("What is the leave policy?", k=5)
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

        persist_path = Path(persist_dir or settings.chroma_persist_dir) / run_id
        persist_path.mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(
            path=str(persist_path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"},
        )

    # ── Public ────────────────────────────────────────────────────────────────

    def index(self, chunks: list[Chunk]) -> int:
        """
        Embed and store all chunks. Idempotent — duplicate IDs are skipped.
        Returns number of chunks indexed.
        """
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = self._embedder.embed_batch(texts)

        ids = [self._chunk_id(c, i) for i, c in enumerate(chunks)]
        metadatas = [
            {
                "source": c.source,
                "page": c.page,
                "chunk_index": c.chunk_index,
                **{k: str(v) for k, v in c.metadata.items()},
            }
            for c in chunks
        ]

        # Upsert in batches to avoid Chroma limits
        batch_size = 100
        for i in range(0, len(chunks), batch_size):
            self._collection.upsert(
                ids=ids[i : i + batch_size],
                embeddings=embeddings[i : i + batch_size],
                documents=texts[i : i + batch_size],
                metadatas=metadatas[i : i + batch_size],
            )

        return len(chunks)

    def query(self, text: str, k: int | None = None) -> list[Chunk]:
        """
        Retrieve top-k most similar chunks above the similarity threshold.
        Returns chunks sorted by relevance (most relevant first).
        """
        k = k or self._top_k
        query_embedding = self._embedder.embed(text)

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, self._collection.count() or 1),
            include=["documents", "metadatas", "distances"],
        )

        chunks: list[Chunk] = []
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for doc, meta, distance in zip(docs, metas, distances):
            # Chroma cosine distance: 0 = identical, 2 = opposite
            # Convert to similarity: 1 - distance/2
            similarity = 1.0 - (distance / 2.0)
            if similarity < self._threshold:
                continue
            chunks.append(
                Chunk(
                    text=doc,
                    source=meta.get("source", "unknown"),
                    page=int(meta.get("page", 0)),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    metadata={"similarity": similarity},
                )
            )

        return chunks

    def count(self) -> int:
        """Number of indexed chunks."""
        return self._collection.count()

    def reconfigure(self, top_k: int | None = None, threshold: float | None = None) -> None:
        """Update retrieval parameters mid-run (used by optimizer)."""
        if top_k is not None:
            self._top_k = top_k
        if threshold is not None:
            self._threshold = threshold

    # ── Private ───────────────────────────────────────────────────────────────

    @staticmethod
    def _chunk_id(chunk: Chunk, index: int) -> str:
        """Deterministic chunk ID from content hash."""
        content = f"{chunk.source}::{chunk.page}::{index}::{chunk.text[:100]}"
        return hashlib.md5(content.encode()).hexdigest()
