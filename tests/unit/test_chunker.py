import pytest
from forgeai.retrieval.chunker import Chunker

def test_fixed_chunker():
    chunker = Chunker(strategy="fixed", chunk_size=10, overlap=2)
    text = "word " * 25
    chunks = chunker._chunk_text(text, "test.txt")
    assert len(chunks) >= 3
    assert chunks[0].source == "test.txt"

def test_sentence_chunker():
    chunker = Chunker(strategy="sentence", chunk_size=20, overlap=5)
    text = "This is the first sentence. Here comes the second one! And finally the third sentence?"
    chunks = chunker._chunk_text(text, "test.txt")
    assert len(chunks) >= 1
    assert "first sentence" in chunks[0].text

def test_semantic_chunker():
    chunker = Chunker(strategy="semantic", chunk_size=50, overlap=0)
    text = "Paragraph one with several words explaining concept A.\n\nParagraph two explaining concept B with distinct content."
    chunks = chunker._chunk_text(text, "test.txt")
    assert len(chunks) == 2
    assert "concept A" in chunks[0].text
    assert "concept B" in chunks[1].text
