"""Retriever service for vector search."""

import logging
from typing import List, Dict, Any, Optional

from app.services.embeddings import embed_query
from app.services.vector_store import get_collection

logger = logging.getLogger(__name__)

TOP_K = 4
MAX_DISTANCE_THRESHOLD = 1.5  # Chroma L2 distance, lower is better

# Fix 3 / BUG 2/3 — Query expansion synonyms for common FinBase terms
_QUERY_SYNONYMS: dict[str, list[str]] = {
    "minimum": ["lowest", "min", "smallest", "starting", "base", "least"],
    "maximum": ["highest", "max", "largest", "ceiling"],
    "early": ["premature", "foreclosure", "before"],
    "closing": ["foreclosure", "prepayment"],
    "closing early": ["foreclosure charges", "prepayment charges"],
    "fd": ["fixed deposit"],
    "fixed deposit": ["fd"],
    "kyc": ["know your customer"],
    "upi": ["unified payments", "unified payments interface"],
    "neon": ["neo card", "neon credit card"],
}


def _expand_query(q: str) -> list[str]:
    """Expand query with common FinBase synonyms."""
    terms = [q]
    q_lower = q.lower()
    for word, alts in _QUERY_SYNONYMS.items():
        if word in q_lower:
            for a in alts:
                terms.append(q_lower.replace(word, a))
    return terms


def retrieve(query: str, category: Optional[str] = None, top_k: int = None) -> List[Dict[str, Any]]:
    """Retrieve relevant chunks for a query.

    Uses hybrid search: expanded queries (semantic + keyword expansion),
    merges results across expanded forms, boosts chunks containing query
    keywords, deduplicates by text prefix.

    Args:
        query: User query.
        category: Optional category filter.
        top_k: Number of results to return.

    Returns:
        List of retrieved chunks with metadata and score.
        Each dict has keys: text, metadata (with source, category, page, section), score.
    """
    top_k = top_k or TOP_K
    collection = get_collection()
    queries = _expand_query(query)

    # Retrieve more candidates internally, then filter to top_k
    # This allows keyword boosts to bring relevant chunks into the final top_k
    internal_k = max(top_k * 4, 20)

    seen = set()
    merged: list[dict] = []

    for q in queries:
        q_embedding = embed_query(q)
        where_filter = None
        if category:
            where_filter = {"category": category}

        results = collection.query(
            query_embeddings=[q_embedding],
            n_results=internal_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        for text, meta, dist in zip(docs, metas, dists):
            key = text[:100].strip().lower()
            if key in seen:
                continue
            seen.add(key)
            merged.append({
                "text": text,
                "metadata": {
                    "source": (meta or {}).get("source"),
                    "category": (meta or {}).get("category"),
                    "page": (meta or {}).get("page"),
                    "section": (meta or {}).get("section"),
                },
                "score": dist if dist is not None else 1.0,
            })

    # Boost chunks that contain query keywords — use moderate boost for
    # exact phrase matches and small boost for individual keyword matches.
    # Only boost if the original distance is reasonably low (< 1.2)
    # to avoid pulling in irrelevant documents via keyword matching.
    keywords = [w for w in query.lower().split() if len(w) > 2]
    for c in merged:
        text_low = c["text"].lower()
        orig_score = c["score"] + 0  # before boost
        # Only apply boosts if the chunk is reasonably relevant (dist < 1.2)
        if orig_score > 1.2:
            continue
        # Exact phrase match (all keywords in order) gets moderate boost
        if query.lower() in text_low:
            c["score"] = (c["score"] or 1.0) - 1.0
            continue
        # Partial phrase match (most keywords present) gets small boost
        hits = sum(1 for k in keywords if k in text_low)
        if hits >= len(keywords) * 0.5:
            c["score"] = (c["score"] or 1.0) - 0.3
        elif hits > 0:
            c["score"] = (c["score"] or 1.0) - hits * 0.1

    # Sort by score (lower = better for L2 distance)
    merged.sort(key=lambda x: x["score"])
    # Filter by distance threshold before returning top_k
    filtered = [c for c in merged if c["score"] <= MAX_DISTANCE_THRESHOLD]
    return filtered[:top_k]