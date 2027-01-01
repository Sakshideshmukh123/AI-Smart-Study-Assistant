"""Reads the text of an uploaded PDF, DOCX or TXT file. Checks the content, not only the file name."""

import codecs
import zipfile
from io import BytesIO

from services.pdf_parser import PdfTooLongError, contains_text, extract_pdf_pages

MAX_UNPACKED = 100 * 1024 * 1024  # A small DOCX can unpack to a huge file.
FILE_TYPES = ("pdf", "docx", "txt")


class UnreadableFile(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def file_type_of(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def check_signature(content: bytes, file_type: str) -> None:
    """Refuse a file whose content is not what its name says."""
    if file_type == "pdf" and not content.startswith(b"%PDF-"):
        raise UnreadableFile("not_a_pdf", "This file is not a PDF.")
    if file_type == "docx":
        try:
            with zipfile.ZipFile(BytesIO(content)) as archive:
                size, names = sum(item.file_size for item in archive.infolist()), archive.namelist()
        except zipfile.BadZipFile as exc:
            raise UnreadableFile("not_a_docx", "This file is not a Word document.") from exc
        if "word/document.xml" not in names:
            raise UnreadableFile("not_a_docx", "This file is not a Word document.")
        if size > MAX_UNPACKED:
            raise UnreadableFile("too_large", "This document is too large when unpacked.")
    if file_type == "txt":
        _decode(content)


def _decode(content: bytes) -> str:
    utf16 = content.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
    try:
        text = content.decode("utf-16" if utf16 else "utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UnreadableFile("not_text", "This file is not plain text. Save it with UTF-8 encoding and try again.") from exc
    if "\x00" in text:
        raise UnreadableFile("not_text", "This file is not plain text.")
    return text


def _read_docx(content: bytes) -> str:
    import docx

    lines = []
    for block in docx.Document(BytesIO(content)).iter_inner_content():
        if hasattr(block, "rows"):
            lines += [" | ".join(dict.fromkeys(cell.text.strip() for cell in row.cells)) for row in block.rows]
        else:
            # Keep list items recognisable, because syllabus topics are often bullets.
            lines.append(f"• {block.text}" if block.style and block.style.name.startswith("List") else block.text)
    return "\n".join(lines)


def extract(content: bytes, file_type: str, max_pages: int) -> tuple[str, int]:
    """Return (text, pages). Word and text files have no fixed pages, so they count as one."""
    check_signature(content, file_type)
    try:
        if file_type == "pdf":
            text, pages = extract_pdf_pages(BytesIO(content), max_pages=max_pages)
        else:
            text, pages = (_read_docx(content) if file_type == "docx" else _decode(content)), 1
    except PdfTooLongError as exc:
        raise UnreadableFile("too_many_pages", str(exc)) from exc
    except UnreadableFile:
        raise
    except Exception as exc:  # The readers raise many error types for damaged or locked files.
        raise UnreadableFile(f"unreadable_{file_type}", f"This {file_type.upper()} is damaged or password protected.") from exc
    if not contains_text(text):
        raise UnreadableFile("no_text", f"This {file_type.upper()} has no readable text. Scanned documents are not supported yet.")
    # PostgreSQL rejects NUL characters and broken Unicode, which some PDFs contain.
    return text.replace("\x00", "").encode("utf-8", "replace").decode("utf-8"), pages
