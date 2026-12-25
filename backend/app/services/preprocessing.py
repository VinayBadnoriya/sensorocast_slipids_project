"""Text preprocessing service for PDF content."""

import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    """Clean whitespace and fix artifacts in text.

    Args:
        text: Raw text from PDF.

    Returns:
        Cleaned text.
    """
    # Fix rupee symbol artifact (□ → ₹)
    text = text.replace("□", "₹")
    text = text.replace("□", "₹")

    # Some PDFs use 'I' as rupee symbol (I999 → ₹999)
    text = re.sub(r"\bI(\d[\d,]*)", "₹\\1", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\n\s*\n", "\n\n", text)

    # Remove page numbers (standalone numbers on their own line)
    text = re.sub(r"^\s*\d+\s*$", "", text, flags=re.MULTILINE)

    return text.strip()


def join_broken_sentences(text: str) -> str:
    """Join sentences broken across lines.

    Args:
        text: Text with potential broken sentences.

    Returns:
        Text with sentences joined.
    """
    # Join lines that don't end with sentence punctuation
    lines = text.split("\n")
    result = []
    for line in lines:
        if result and not result[-1].endswith((".", "!", "?", ":", ";")):
            result[-1] = result[-1] + " " + line.strip()
        else:
            result.append(line.strip())
    return "\n".join(result)


def preprocess_documents(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Preprocess all documents.

    Args:
        documents: List of page dicts from document_loader.

    Returns:
        List of cleaned page dicts.
    """
    processed = []
    for doc in documents:
        cleaned = clean_text(doc["text"])
        cleaned = join_broken_sentences(cleaned)
        processed.append({
            "text": cleaned,
            "page": doc["page"],
            "source": doc["source"],
            "category": doc["category"],
        })
    logger.info(f"Preprocessed {len(processed)} documents")
    return processed


def audit_data_quality(documents: List[Dict[str, Any]], samples_per_pdf: int = 2) -> None:
    """Print sample cleaned sections for manual comparison.

    Args:
        documents: List of processed documents.
        samples_per_pdf: Number of samples to print per PDF.
    """
    from collections import defaultdict
    by_source = defaultdict(list)
    for doc in documents:
        by_source[doc["source"]].append(doc)

    for source, docs in by_source.items():
        print(f"\n=== {source} ===")
        for doc in docs[:samples_per_pdf]:
            print(f"Page {doc['page']}: {doc['text'][:300]}...")
            print("-" * 40)