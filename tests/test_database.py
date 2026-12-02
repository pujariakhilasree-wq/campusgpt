"""Tests for the SQLite chat history."""

import pytest

from src import database


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Give every test its own empty database so real data is never touched."""
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()


def test_create_and_list_conversations_newest_first():
    first = database.create_conversation("First")
    second = database.create_conversation("Second")
    titles = [c["title"] for c in database.list_conversations()]
    assert titles == ["Second", "First"]
    assert first != second


def test_messages_are_returned_in_order():
    cid = database.create_conversation("Chat")
    database.add_message(cid, "user", "Hello")
    database.add_message(cid, "assistant", "Hi there", sources="rules.txt (page 1)")
    messages = database.get_messages(cid)
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["sources"] == "rules.txt (page 1)"


def test_invalid_role_is_rejected():
    cid = database.create_conversation("Chat")
    with pytest.raises(ValueError):
        database.add_message(cid, "hacker", "Hello")


def test_empty_message_is_rejected():
    cid = database.create_conversation("Chat")
    with pytest.raises(ValueError):
        database.add_message(cid, "user", "   ")


def test_deleting_conversation_deletes_its_messages():
    cid = database.create_conversation("Chat")
    database.add_message(cid, "user", "Hello")
    database.delete_conversation(cid)
    assert database.list_conversations() == []
    assert database.get_messages(cid) == []


def test_clear_messages_keeps_the_conversation():
    cid = database.create_conversation("Chat")
    database.add_message(cid, "user", "Hello")
    database.clear_messages(cid)
    assert database.get_messages(cid) == []
    assert len(database.list_conversations()) == 1


def test_long_titles_are_shortened():
    database.create_conversation("x" * 500)
    assert len(database.list_conversations()[0]["title"]) == 80


def test_rename_conversation():
    cid = database.create_conversation("Old")
    database.rename_conversation(cid, "New name")
    assert database.list_conversations()[0]["title"] == "New name"


def test_conversations_are_private_to_their_owner():
    database.create_conversation("Mine", owner_id="alice")
    database.create_conversation("Theirs", owner_id="bob")
    titles = [c["title"] for c in database.list_conversations("alice")]
    assert titles == ["Mine"]