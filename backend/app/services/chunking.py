"""Chunking service for documents."""

from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

CHUNK_SIZE = 700
CHUNK_OVERLAP = 100


def chunk_documents(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Split documents into chunks with metadata.

    Args:
        documents: List of page dicts.

    Returns:
        List of chunk dicts with metadata.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        add_start_index=True,
    )

    chunks = []
    for doc in documents:
        splits = splitter.split_text(doc["text"])
        for i, split in enumerate(splits):
            chunks.append({
                "text": split,
                "source": doc["source"],
                "category": doc["category"],
                "page": doc["page"],
                "chunk_id": f"{doc['source']}_p{doc['page']}_c{i}",
            })

    logger.info(f"Created {len(chunks)} chunks from {len(documents)} documents")
    return chunks