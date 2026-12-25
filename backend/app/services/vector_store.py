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
        documents: List of chunk dicts with metadata.
        force: If True, re-index all documents.

    Returns:
        Number of documents indexed.
    """
    collection = get_collection()

    if not documents:
        logger.warning("No documents to index")
        return 0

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