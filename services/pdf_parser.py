"""
PDF extraction utility for syllabus, question papers, and faculty notes.
"""

import re

from pypdf import PdfReader


class PdfTooLongError(ValueError):
    """The PDF has more pages than allowed."""


def contains_text(text: str) -> bool:
    """False when a PDF only produced page markers, as scanned documents do."""
    return bool(re.sub(r"--- Page \d+ ---", "", text).strip())


def extract_pdf_pages(file_obj, max_pages: int | None = None) -> tuple[str, int]:
    """
    Extracts text and page count from an uploaded PDF file.
    
    Args:
        file_obj: Streamlit UploadedFile or file-like object.
        max_pages: Refuse longer files before reading their text.
        
    Returns:
        tuple[str, int]: (combined_text, total_page_count)
    """
    reader = PdfReader(file_obj)
    if max_pages and len(reader.pages) > max_pages:
        raise PdfTooLongError(f"The PDF has {len(reader.pages)} pages. The limit is {max_pages}.")
    full_text = ""
    for i, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        full_text += f"\n--- Page {i + 1} ---\n" + page_text

    return full_text, len(reader.pages)
