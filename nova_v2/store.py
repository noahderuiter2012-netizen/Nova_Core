"""Small SQLite persistence layer for NOVA conversations and explicit memories."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class Store:
    def __init__(self, database_path: str):
        self.path = database_path
        if database_path != ":memory:":
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_messages_session
                    ON messages(session_id, id);
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    memory_key TEXT NOT NULL UNIQUE,
                    memory_value TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def history(self, session_id: str, limit: int = 24) -> list[dict[str, str]]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT role, content FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (session_id, max(1, limit)),
            ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]

    def add_exchange(self, session_id: str, user_text: str, assistant_text: str) -> None:
        with self.connect() as db:
            db.executemany(
                "INSERT INTO messages(session_id, role, content) VALUES (?, ?, ?)",
                [(session_id, "user", user_text), (session_id, "assistant", assistant_text)],
            )

    def clear_history(self, session_id: str) -> None:
        with self.connect() as db:
            db.execute("DELETE FROM messages WHERE session_id=?", (session_id,))

    def memories(self) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT id, memory_key, memory_value, created_at FROM memories ORDER BY id"
            ).fetchall()
        return [dict(row) for row in rows]

    def remember(self, key: str, value: str) -> None:
        with self.connect() as db:
            db.execute(
                """INSERT INTO memories(memory_key, memory_value) VALUES (?, ?)
                   ON CONFLICT(memory_key) DO UPDATE SET memory_value=excluded.memory_value""",
                (key, value),
            )

    def forget(self, memory_id: int) -> bool:
        with self.connect() as db:
            cursor = db.execute("DELETE FROM memories WHERE id=?", (memory_id,))
            return cursor.rowcount > 0
