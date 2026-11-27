"""
Document chunker with three strategies:
- fixed   : split by token count with overlap
- sentence: split at sentence boundaries
- semantic : fixed but respects paragraph breaks
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import pdfplumber
from pypdf import PdfReader


@dataclass
class Chunk:
    """A single document chunk with metadata."""

    text: str
    source: str            # filename
    page: int              # 0-indexed page number
    chunk_index: int       # position within the document
    char_start: int = 0
    char_end: int = 0
    metadata: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.text.split())


ChunkStrategy = Literal["fixed", "sentence", "semantic"]


class Chunker:
    """
    Configurable chunker that ingests PDFs and CSVs into Chunk objects.

    Args:
        strategy   : chunking algorithm
        chunk_size : approximate word count per chunk
        overlap    : word count of overlap between consecutive chunks
    """

    def __init__(
        self,
        strategy: ChunkStrategy = "sentence",
        chunk_size: int = 512,
        overlap: int = 64,
        chunk_overlap: int | None = None,
    ):
        if chunk_overlap is not None:
            overlap = chunk_overlap
        self.strategy = strategy
        self.chunk_size = chunk_size
        self.overlap = overlap

    # ── Public ───────────────────────────────────────────────────────────────

    def chunk_file(self, path: Path) -> list[Chunk]:
        """Auto-detect file type and chunk accordingly."""
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            return self._chunk_pdf(path)
        elif suffix == ".csv":
            return self._chunk_csv(path)
        elif suffix in (".txt", ".md"):
            return self._chunk_text(path.read_text(encoding="utf-8"), path.name)
        else:
            # Try reading as plain text
            try:
                return self._chunk_text(path.read_text(encoding="utf-8"), path.name)
            except Exception:
                return []

    def chunk_directory(self, directory: Path) -> list[Chunk]:
        """Chunk all supported documents in a directory."""
        all_chunks: list[Chunk] = []
        supported = {".pdf", ".csv", ".txt", ".md"}
        for file_path in sorted(directory.iterdir()):
            if file_path.suffix.lower() in supported and file_path.is_file():
                all_chunks.extend(self.chunk_file(file_path))
        return all_chunks

    # ── Private ───────────────────────────────────────────────────────────────

    def _chunk_pdf(self, path: Path) -> list[Chunk]:
        """Extract text page by page then apply chunking strategy."""
        pages: list[tuple[int, str]] = []
        try:
            with pdfplumber.open(path) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        pages.append((i, text))
        except Exception:
            # Fallback to pypdf
            reader = PdfReader(str(path))
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append((i, text))

        chunks: list[Chunk] = []
        for page_num, page_text in pages:
            page_chunks = self._apply_strategy(page_text, path.name, page_num)
            chunks.extend(page_chunks)
        return chunks

    def _chunk_csv(self, path: Path) -> list[Chunk]:
        """Convert each CSV row group into a text chunk."""
        import pandas as pd

        df = pd.read_csv(path)
        rows_per_chunk = max(1, self.chunk_size // 20)  # ~20 words per row
        chunks: list[Chunk] = []

        for i in range(0, len(df), rows_per_chunk):
            batch = df.iloc[i : i + rows_per_chunk]
            text = batch.to_string(index=False)
            chunks.append(
                Chunk(
                    text=text,
                    source=path.name,
                    page=0,
                    chunk_index=len(chunks),
                    char_start=i,
                    char_end=i + len(batch),
                    metadata={"columns": list(df.columns)},
                )
            )
        return chunks

    def _chunk_text(self, text: str, source: str) -> list[Chunk]:
        return self._apply_strategy(text, source, 0)

    def _apply_strategy(self, text: str, source: str, page: int) -> list[Chunk]:
        if self.strategy == "fixed":
            return self._fixed_chunks(text, source, page)
        elif self.strategy == "sentence":
            return self._sentence_chunks(text, source, page)
        else:  # semantic
            return self._semantic_chunks(text, source, page)

    def _fixed_chunks(self, text: str, source: str, page: int) -> list[Chunk]:
        words = text.split()
        chunks: list[Chunk] = []
        step = max(1, self.chunk_size - self.overlap)
        idx = 0

        while idx < len(words):
            window = words[idx : idx + self.chunk_size]
            chunk_text = " ".join(window)
            chunks.append(
                Chunk(
                    text=chunk_text,
                    source=source,
                    page=page,
                    chunk_index=len(chunks),
                )
            )
            idx += step

        return chunks

    def _sentence_chunks(self, text: str, source: str, page: int) -> list[Chunk]:
        """Split at sentence boundaries, grouping into ~chunk_size word windows."""
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        chunks: list[Chunk] = []
        current: list[str] = []
        current_words = 0

        for sentence in sentences:
            sentence_words = len(sentence.split())
            if current_words + sentence_words > self.chunk_size and current:
                chunks.append(
                    Chunk(
                        text=" ".join(current),
                        source=source,
                        page=page,
                        chunk_index=len(chunks),
                    )
                )
                # Overlap: keep last N words
                overlap_text = " ".join(current).split()
                current = [" ".join(overlap_text[-self.overlap :])] if self.overlap else []
                current_words = len(current[0].split()) if current else 0

            current.append(sentence)
            current_words += sentence_words

        if current:
            chunks.append(
                Chunk(
                    text=" ".join(current),
                    source=source,
                    page=page,
                    chunk_index=len(chunks),
                )
            )
        return chunks

    def _semantic_chunks(self, text: str, source: str, page: int) -> list[Chunk]:
        """
        Respect paragraph breaks: treat double newlines as hard boundaries,
        then apply fixed chunking within paragraphs.
        """
        paragraphs = re.split(r"\n{2,}", text.strip())
        chunks: list[Chunk] = []

        for para in paragraphs:
            if not para.strip():
                continue
            para_words = para.split()
            if len(para_words) <= self.chunk_size:
                chunks.append(
                    Chunk(
                        text=para.strip(),
                        source=source,
                        page=page,
                        chunk_index=len(chunks),
                    )
                )
            else:
                # Too long — apply fixed chunking within paragraph
                sub = self._fixed_chunks(para, source, page)
                for c in sub:
                    c.chunk_index = len(chunks)
                    chunks.append(c)

        return chunks
