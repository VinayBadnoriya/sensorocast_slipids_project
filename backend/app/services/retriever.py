"""Retriever service for vector search."""

import logging
from typing import List, Dict, Any, Optional

from app.services.embeddings import embed_query
from app.services.vector_store import get_collection

logger = logging.getLogger(__name__)

TOP_K = 4
MAX_DISTANCE_THRESHOLD = 1.5  # Chroma L2 distance, lower is better


def retrieve(query: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve relevant chunks for a query.

    Args:
        query: User query.
        category: Optional category filter.

    Returns:
        List of retrieved chunks with metadata and score.
    """
    collection = get_collection()
    query_embedding = embed_query(query)

    where_filter = None
    if category:
        where_filter = {"category": category}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    retrieved = []
    for i in range(len(results["ids"][0])):
        distance = results["distances"][0][i]
        if distance > MAX_DISTANCE_THRESHOLD:
            continue

        retrieved.append({
            "text": results["documents"][0][i],
            "source": results["metadatas"][0][i]["source"],
            "category": results["metadatas"][0][i]["category"],
            "page": results["metadatas"][0][i]["page"],
            "distance": distance,
        })

    logger.info(f"Retrieved {len(retrieved)} chunks for query: {query[:50]}")
    return retrieved