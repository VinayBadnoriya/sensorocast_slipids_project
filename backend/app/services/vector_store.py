"""Vector store service using ChromaDB."""

import hashlib
import logging
from pathlib import Path
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.services.embeddings import embed_texts

logger = logging.getLogger(__name__)

COLLECTION_NAME = "finbase_chunks"
_client = None
_collection = None


def get_client():
    """Get singleton ChromaDB client."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=settings.VECTOR_DB_PATH,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        logger.info(f"ChromaDB client initialized at {settings.VECTOR_DB_PATH}")
    return _client


def get_collection():
    """Get or create collection."""
    global _collection
    if _collection is None:
        client = get_client()
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "l2"},
        )
        logger.info(f"Collection '{COLLECTION_NAME}' ready")
    return _collection


def _file_hash(file_path: Path) -> str:
    """Hash file content."""
    return hashlib.md5(file_path.read_bytes()).hexdigest()


def index_documents(documents: List[Dict[str, Any]], force: bool = False) -> int:
    """Index documents into vector store.

    Args:
        documents: List of chunk dicts with metadata (nested under "metadata" key
            or flat source/category/page/section keys).
        force: If True, re-index all documents.

    Returns:
        Number of documents indexed.
    """
    collection = get_collection()

    if not documents:
        logger.warning("No documents to index")
        return 0

    # Extract metadata for indexing (support both nested and flat formats)
    enriched = []
    for doc in documents:
        meta = doc.get("metadata") or {}
        enriched.append({
            "text": doc["text"],
            "source": meta.get("source") or doc.get("source"),
            "category": meta.get("category") or doc.get("category"),
            "page": meta.get("page") or doc.get("page"),
            "section": meta.get("section") or doc.get("section"),
            "chunk_id": doc.get("chunk_id") or f"{doc['text'][:300].strip().lower()[:300]}",
        })

    # Fix 1 — Deduplicate exact duplicate text chunks before upsert
    seen = set()
    unique_docs: list[dict] = []
    for doc in enriched:
        key = doc["text"].strip()[:300].lower()
        if key in seen:
            logger.info("Skipping duplicate chunk %s", doc.get("chunk_id", "unknown"))
            continue
        seen.add(key)
        unique_docs.append(doc)

    logger.info("Dedup: %d -> %d unique chunks", len(enriched), len(unique_docs))
    documents = unique_docs

    # Check if already indexed
    if not force and collection.count() > 0:
        logger.info(f"Collection already has {collection.count()} documents, skipping indexing")
        return collection.count()

    # Upsert documents
    ids = [doc["chunk_id"] for doc in documents]
    texts = [doc["text"] for doc in documents]
    embeddings = embed_texts(texts)
    metadatas = [
        {
            "source": doc["source"],
            "category": doc["category"],
            "page": doc["page"],
            "section": doc.get("section"),
        }
        for doc in documents
    ]

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )

    logger.info(f"Indexed {len(documents)} documents")
    return len(documents)


def auto_reindex_on_startup(data_dir: Path) -> None:
    """Auto-reindex if collection is empty (critical for Render free tier).

    Args:
        data_dir: Directory containing PDF files.
    """
    collection = get_collection()
    if collection.count() == 0:
        logger.warning("Collection empty, auto-reindexing from data directory")
        from app.services.document_loader import load_all_pdfs
        from app.services.preprocessing import preprocess_documents
        from app.services.chunking import chunk_documents

        docs = load_all_pdfs(data_dir)
        processed = preprocess_documents(docs)
        chunks = chunk_documents(processed)
        index_documents(chunks, force=True)
        logger.info(f"Auto-reindex complete: {collection.count()} documents")
    else:
        logger.info(f"Collection has {collection.count()} documents, no reindex needed")