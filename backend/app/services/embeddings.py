"""Embedding service using sentence-transformers."""

from sentence_transformers import SentenceTransformer
from typing import List
import logging

logger = logging.getLogger(__name__)

_model = None


def get_model() -> SentenceTransformer:
    """Get singleton embedding model."""
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("Loaded embedding model: all-MiniLM-L6-v2")
    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a list of texts.

    Args:
        texts: List of text strings.

    Returns:
        List of embedding vectors.
    """
    model = get_model()
    embeddings = model.encode(texts, show_progress_bar=False)
    logger.info(f"Embedded {len(texts)} texts, dimension: {len(embeddings[0])}")
    return embeddings.tolist()


def embed_query(query: str) -> List[float]:
    """Embed a single query.

    Args:
        query: Query string.

    Returns:
        Embedding vector.
    """
    model = get_model()
    embedding = model.encode([query], show_progress_bar=False)
    return embedding[0].tolist()