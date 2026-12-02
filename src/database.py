"""SQLite storage for conversations and chat messages."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from src.config import DB_PATH

VALID_ROLES = ("user", "assistant")


@contextmanager
def get_connection():
    """Open a database connection, save changes, and always close it."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    """Create the tables if they do not exist yet."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL
                    REFERENCES conversations(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                sources TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(conversations)")]
        if "owner_id" not in columns:
            conn.execute(
                "ALTER TABLE conversations ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'local'"
            )


def create_conversation(title: str = "New chat", owner_id: str = "local") -> int:
    """Create a conversation for an owner and return its id."""
    title = (title or "New chat").strip()[:80]
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO conversations (title, created_at, owner_id) VALUES (?, ?, ?)",
            (title, _now(), owner_id),
        )
        return cursor.lastrowid


def list_conversations(owner_id: str = "local") -> list[dict]:
    """Return one owner's conversations, newest first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at FROM conversations "
            "WHERE owner_id = ? ORDER BY id DESC",
            (owner_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def rename_conversation(conversation_id: int, title: str) -> None:
    """Change the title of a conversation."""
    title = (title or "").strip()[:80]
    if not title:
        return
    with get_connection() as conn:
        conn.execute(
            "UPDATE conversations SET title = ? WHERE id = ?",
            (title, conversation_id),
        )


def delete_conversation(conversation_id: int) -> None:
    """Delete a conversation and all of its messages."""
    with get_connection() as conn:
        conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))


def add_message(
    conversation_id: int, role: str, content: str, sources: str = ""
) -> None:
    """Save one message to a conversation."""
    if role not in VALID_ROLES:
        raise ValueError(f"role must be one of {VALID_ROLES}, got '{role}'")
    if not content or not content.strip():
        raise ValueError("Message content cannot be empty.")
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, sources, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (conversation_id, role, content, sources, _now()),
        )


def get_messages(conversation_id: int) -> list[dict]:
    """Return all messages of a conversation, oldest first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT role, content, sources, created_at FROM messages "
            "WHERE conversation_id = ? ORDER BY id ASC",
            (conversation_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def clear_messages(conversation_id: int) -> None:
    """Remove all messages from a conversation but keep the conversation."""
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM messages WHERE conversation_id = ?", (conversation_id,)
        )