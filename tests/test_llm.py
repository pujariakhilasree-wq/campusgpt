"""Tests for the Claude module. None of these call the real API."""

import pytest

from src import config, llm


def test_message_history_always_starts_with_a_user_message():
    history = [
        {"role": "assistant", "content": "old reply"},
        {"role": "user", "content": "old question"},
    ]
    messages = llm._build_messages(history, "new question", None)
    assert messages[0]["role"] == "user"
    assert messages[-1] == {"role": "user", "content": "new question"}


def test_only_recent_history_is_sent():
    history = []
    for i in range(50):
        history.append({"role": "user", "content": f"q{i}"})
        history.append({"role": "assistant", "content": f"a{i}"})
    messages = llm._build_messages(history, "latest", None)
    assert len(messages) <= llm.MAX_HISTORY_MESSAGES + 1


def test_document_passages_are_wrapped_in_tags():
    chunks = [{"source": "rules.txt", "page": 3, "text": "75 percent attendance"}]
    messages = llm._build_messages([], "What is the rule?", chunks)
    content = messages[-1]["content"]
    assert "<documents>" in content
    assert "rules.txt, page 3" in content
    assert "Question: What is the rule?" in content


def test_empty_question_is_rejected():
    with pytest.raises(llm.LLMError):
        list(llm.stream_answer([], "   "))


def test_too_long_question_is_rejected():
    long_question = "a" * (config.MAX_MESSAGE_CHARS + 1)
    with pytest.raises(llm.LLMError):
        list(llm.stream_answer([], long_question))


def test_missing_api_key_gives_a_friendly_error(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    with pytest.raises(llm.LLMError) as error:
        list(llm.stream_answer([], "Hello"))
    assert "switched off" in str(error.value)