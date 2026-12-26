"""Document loading service using PyMuPDF."""

import fitz
import logging
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# Fix 4 — Category remapping per assignment requirements
CATEGORY_MAP = {
    "sample_1.pdf": "fixed_deposits_wealth",
    "sample_2.pdf": "payments_upi",
    "sample_3.pdf": "credit_cards",
    "sample_4.pdf": "savings_banking",
    "sample_5.pdf": "personal_loans",
    "sample_6.pdf": "kyc_security",
}


def load_pdf(pdf_path: Path) -> List[Dict[str, Any]]:
    """Load PDF and extract text with tables.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        List of dicts with 'text', 'page', 'source', 'category'.
    """
    doc = fitz.open(str(pdf_path))
    pages = []

    for page_num, page in enumerate(doc, start=1):
        text = page.get_text()

        # Extract tables
        tables = page.find_tables()
        table_text = ""
        for table in tables:
            for row in table.extract():
                if row:
                    table_text += " | ".join(str(cell) if cell else "" for cell in row) + "\n"

        if table_text:
            text = text + "\n\n" + table_text

        category = CATEGORY_MAP.get(pdf_path.name, pdf_path.stem)
        pages.append({
            "text": text,
            "page": page_num,
            "source": pdf_path.name,
            "category": category,
        })

    doc.close()
    logger.info(f"Loaded {len(pages)} pages from {pdf_path.name}")
    return pages


def load_all_pdfs(data_dir: Path) -> List[Dict[str, Any]]:
    """Load all PDFs from a directory.

    Args:
        data_dir: Directory containing PDF files.

    Returns:
        List of all page dicts from all PDFs.
    """
    all_pages = []
    for pdf_path in sorted(data_dir.glob("*.pdf")):
        all_pages.extend(load_pdf(pdf_path))
    logger.info(f"Loaded {len(all_pages)} total pages from {data_dir}")
    return all_pages