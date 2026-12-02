"""Safely read PDF and TXT files and split them into searchable chunks."""

import io
import re
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from src import config

ALLOWED_EXTENSIONS = {".pdf", ".txt"}
MAX_PAGES = 300
CHUNK_SIZE = 800      # characters per chunk
CHUNK_OVERLAP = 150   # characters shared between neighbouring chunks


class DocumentError(Exception):
    """An error with a message that is safe to show to the user."""


def safe_filename(filename: str) -> str:
    """Strip folders and unusual characters from an uploaded file name."""
    name = Path(filename or "").name
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip()
    return name[:100] or "document"


def validate_upload(filename: str, size_bytes: int) -> None:
    """Check file type and size before reading the file."""
    extension = Path(filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise DocumentError("Only PDF and TXT files are supported.")
    if size_bytes <= 0:
        raise DocumentError("This file is empty.")
    if size_bytes > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise DocumentError(f"File is too large (maximum {config.MAX_UPLOAD_MB} MB).")


def _read_pdf(data: bytes, source: str) -> list[dict]:
    if not data.lstrip().startswith(b"%PDF"):
        raise DocumentError("This file does not look like a real PDF.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError("This PDF is password-protected and cannot be read.")
        if len(reader.pages) > MAX_PAGES:
            raise DocumentError(f"This PDF has too many pages (maximum {MAX_PAGES}).")
        pages = []
        for number, page in enumerate(reader.pages, start=1):
            text = " ".join((page.extract_text() or "").split())
            if text:
                pages.append({"source": source, "page": number, "text": text})
    except DocumentError:
        raise
    except (PdfReadError, ValueError, KeyError, OSError) as exc:
        raise DocumentError("This PDF could not be read. It may be damaged.") from exc

    if not pages:
        raise DocumentError(
            "No readable text found. This may be a scanned PDF made of images."
        )
    return pages


def _read_txt(data: bytes, source: str) -> list[dict]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1")
    text = " ".join(text.split())
    if not text:
        raise DocumentError("This text file has no content.")
    return [{"source": source, "page": 1, "text": text}]


def extract_pages(data: bytes, filename: str) -> list[dict]:
    """Return a list of {"source", "page", "text"} for a PDF or TXT file."""
    validate_upload(filename, len(data))
    source = safe_filename(filename)
    if Path(filename).suffix.lower() == ".pdf":
        return _read_pdf(data, source)
    return _read_txt(data, source)


def chunk_text(
    text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    """Split text into overlapping pieces, cutting at spaces when possible."""
    text = " ".join(text.split())
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start, end)
            if space > start + size // 2:
                end = space
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
        next_space = text.find(" ", start, end)
        if next_space != -1:
            start = next_space + 1
    return chunks


def chunk_pages(pages: list[dict]) -> list[dict]:
    """Chunk every page, keeping the source file name and page number."""
    chunks = []
    for page in pages:
        for piece in chunk_text(page["text"]):
            chunks.append(
                {"source": page["source"], "page": page["page"], "text": piece}
            )
    return chunks