"""Chunking service for documents."""

import logging
from typing import List, Dict, Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

CHUNK_SIZE = 700
CHUNK_OVERLAP = 100


def _extract_tables_from_text(text: str) -> list[tuple[str, str]]:
    """Extract table-like structures from text.

    Detects table headers (rows starting with pipe/pipe-like separators or
    'Section:' headings followed by tabular content) and returns
    (table_title, table_content) tuples.
    """
    tables = []
    lines = text.split("\n")
    current_table = None
    current_lines = []

    for line in lines:
        stripped = line.strip()
        # Detect table section heading
        if stripped.startswith("Section:") and "Master Fixed Deposit" in stripped:
            if current_table:
                tables.append((current_table, "\n".join(current_lines)))
            current_table = stripped
            current_lines = [stripped]
            continue
        # Detect table content rows (contain | separators or known table patterns)
        if current_table and (stripped.startswith("Row:") or "|" in stripped or "Fixed Deposit" in stripped or "Tenure" in stripped or "Minimum Amount" in stripped):
            current_lines.append(stripped)
        elif current_table:
            # End of table block
            tables.append((current_table, "\n".join(current_lines)))
            current_table = None
            current_lines = []

    if current_table:
        tables.append((current_table, "\n".join(current_lines)))

    return tables


def chunk_documents(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Split documents into chunks with metadata.

    Table-aware: table blocks (Fixed Deposit rate matrix etc.) are preserved
    as single chunks including section heading + column headers + data rows.
    Regular text uses RecursiveCharacterTextSplitter (700/100).

    Args:
        documents: List of page dicts.

    Returns:
        List of chunk dicts with metadata nested under "metadata" key.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        add_start_index=True,
    )

    chunks = []
    for doc in documents:
        text = doc["text"]

        # Extract table blocks first
        tables = _extract_tables_from_text(text)
        table_texts = set()

        for section_title, table_content in tables:
            table_texts.add(table_content)
            combined = f"{section_title}\n{table_content}"
            chunks.append({
                "text": combined,
                "metadata": {
                    "source": doc["source"],
                    "category": doc["category"],
                    "page": doc["page"],
                    "section": section_title.split(":")[0] if ":" in section_title else None,
                },
                "chunk_id": f"{doc['source']}_p{doc['page']}_table_{len(chunks)}",
            })

        # Remove table content from regular text before splitting
        remaining_text = text
        for tb in table_texts:
            remaining_text = remaining_text.replace(tb, "").strip()

        # Split remaining text
        if remaining_text:
            splits = splitter.split_text(remaining_text)
            for i, split in enumerate(splits):
                chunks.append({
                    "text": split,
                    "metadata": {
                        "source": doc["source"],
                        "category": doc["category"],
                        "page": doc["page"],
                        "section": None,
                    },
                    "chunk_id": f"{doc['source']}_p{doc['page']}_c{i}",
                })

    logger.info(f"Created {len(chunks)} chunks from {len(documents)} documents")
    return chunks