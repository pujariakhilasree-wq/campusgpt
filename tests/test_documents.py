"""Tests for reading, validating, and chunking documents."""

import io

import pytest
from pypdf import PdfWriter

from src import documents


def test_txt_file_is_read_with_source_and_page():
    pages = documents.extract_pages(b"Attendance must be 75 percent.", "rules.txt")
    assert pages == [
        {"source": "rules.txt", "page": 1, "text": "Attendance must be 75 percent."}
    ]


def test_unsupported_file_type_is_rejected():
    with pytest.raises(documents.DocumentError):
        documents.validate_upload("virus.exe", 100)


def test_empty_file_is_rejected():
    with pytest.raises(documents.DocumentError):
        documents.validate_upload("notes.txt", 0)


def test_oversized_file_is_rejected():
    too_big = (documents.config.MAX_UPLOAD_MB + 1) * 1024 * 1024
    with pytest.raises(documents.DocumentError):
        documents.validate_upload("notes.txt", too_big)


def test_fake_pdf_is_rejected():
    with pytest.raises(documents.DocumentError):
        documents.extract_pages(b"this is not really a pdf", "fake.pdf")


def test_pdf_without_text_gives_a_clear_error():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    buffer = io.BytesIO()
    writer.write(buffer)
    with pytest.raises(documents.DocumentError) as error:
        documents.extract_pages(buffer.getvalue(), "scan.pdf")
    assert "No readable text" in str(error.value)


def test_safe_filename_removes_folders_and_odd_characters():
    assert documents.safe_filename("../../secret/notes.txt") == "notes.txt"
    assert documents.safe_filename("my<file>.pdf") == "my_file_.pdf"


def test_short_text_becomes_one_chunk():
    assert documents.chunk_text("A short sentence.") == ["A short sentence."]


def test_empty_text_gives_no_chunks():
    assert documents.chunk_text("   ") == []


def test_chunks_are_not_too_long_and_cover_all_words():
    words = [f"tok{i:04d}" for i in range(500)]
    chunks = documents.chunk_text(" ".join(words))
    assert len(chunks) > 1
    assert all(len(chunk) <= documents.CHUNK_SIZE for chunk in chunks)
    for word in words:
        assert any(word in chunk for chunk in chunks)


def test_chunk_pages_keeps_source_and_page_number():
    pages = [{"source": "rules.pdf", "page": 7, "text": "Exam rules apply to all."}]
    chunks = documents.chunk_pages(pages)
    assert chunks[0]["source"] == "rules.pdf"
    assert chunks[0]["page"] == 7
