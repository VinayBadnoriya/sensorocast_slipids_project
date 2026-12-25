"""Unit and integration tests for FinBase RAG pipeline."""

import pytest
from pathlib import Path
from app.services.document_loader import load_pdf
from app.services.preprocessing import clean_text
from app.services.chunking import chunk_documents
from app.services.embeddings import embed_query
from app.services.retriever import retrieve
from app.services.llm_service import generate_answer

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_pdf_loading():
    """Test loading sample PDF."""
    pdf_path = DATA_DIR / "sample_5.pdf"
    if pdf_path.exists():
        pages = load_pdf(pdf_path)
        assert len(pages) > 0
        assert "text" in pages[0]


def test_preprocessing():
    """Test text cleaning."""
    raw = "Hello   world □999 \n\n 123"
    cleaned = clean_text(raw)
    assert "₹999" in cleaned
    assert "Hello world" in cleaned


def test_chunking():
    """Test document chunking."""
    doc = [{"text": "A" * 1500, "source": "test.pdf", "category": "test", "page": 1}]
    chunks = chunk_documents(doc)
    assert len(chunks) > 1
    assert "chunk_id" in chunks[0]


def test_embedding():
    """Test query embedding dimension."""
    emb = embed_query("test query")
    assert len(emb) == 384


def test_retrieval():
    """Test retrieval for personal loan foreclosure."""
    retrieved = retrieve("foreclosure charge")
    assert len(retrieved) > 0
    assert retrieved[0]["source"] == "sample_5.pdf"


def test_unsupported_retrieval():
    """Test retrieval for unsupported query returns empty or high distance."""
    retrieved = retrieve("what is the capital of France quantum physics")
    # Should be empty or filtered out
    assert len(retrieved) == 0 or all(r["distance"] > 1.5 for r in retrieved)


def test_llm_fallback_insufficient():
    """Test LLM service fallback when context is empty."""
    res = generate_answer("what is the capital of France?", [])
    assert res["grounded"] is False
    assert "don't have enough information" in res["answer"]
