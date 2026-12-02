"""Tests for document search (retrieval)."""

from src import rag

CHUNKS = [
    {
        "source": "rules.txt",
        "page": 1,
        "text": "Students must maintain at least 75 percent attendance for semester exams.",
    },
    {
        "source": "library.txt",
        "page": 2,
        "text": "The central library is open from 9 am to 5 pm on all weekdays.",
    },
]


def test_search_finds_the_right_chunk_with_its_source():
    index = rag.build_index(CHUNKS)
    results = index.search("what attendance is needed for exams?")
    assert results[0]["source"] == "rules.txt"
    assert results[0]["page"] == 1


def test_search_returns_nothing_for_unrelated_questions():
    index = rag.build_index(CHUNKS)
    assert index.search("how to cook biryani") == []


def test_empty_question_returns_nothing():
    index = rag.build_index(CHUNKS)
    assert index.search("   ") == []


def test_building_an_index_with_no_chunks_returns_none():
    assert rag.build_index([]) is None


def test_format_sources_removes_duplicates():
    results = [
        {"source": "rules.txt", "page": 1},
        {"source": "rules.txt", "page": 1},
        {"source": "library.txt", "page": 2},
    ]
    assert rag.format_sources(results) == "rules.txt (page 1), library.txt (page 2)"