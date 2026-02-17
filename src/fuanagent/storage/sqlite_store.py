"""SQLite storage backend for sessions, memory, and exec audits."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


class SQLiteStore:
    def __init__(
        self,
        db_path: Path,
        journal_mode: str = "WAL",
        synchronous: str = "NORMAL",
    ) -> None:
        self._db_path = db_path.expanduser()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._journal_mode = str(journal_mode or "WAL").upper()
        self._synchronous = str(synchronous or "NORMAL").upper()
        self._init_db()

    @property
    def path(self) -> Path:
        return self._db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        conn.execute(f"PRAGMA journal_mode={self._journal_mode};")
        conn.execute(f"PRAGMA synchronous={self._synchronous};")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_key TEXT PRIMARY KEY,
                    channel TEXT NOT NULL,
                    chat_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_key TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    extra_json TEXT NOT NULL DEFAULT '{}',
                    FOREIGN KEY(session_key) REFERENCES sessions(session_key) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_messages_session_id
                    ON messages(session_key, id);

                CREATE TABLE IF NOT EXISTS memory_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    date_key TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_memory_type_date
                    ON memory_entries(type, date_key, id);

                CREATE TABLE IF NOT EXISTS exec_audits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    session_key TEXT,
                    channel TEXT,
                    chat_id TEXT,
                    sender_id TEXT,
                    command TEXT NOT NULL,
                    working_dir TEXT,
                    timeout_seconds INTEGER,
                    status TEXT,
                    exit_code INTEGER,
                    error TEXT,
                    policy_action TEXT,
                    original_command TEXT,
                    rewritten_command TEXT,
                    output_file TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_exec_session
                    ON exec_audits(session_key, id);
                """
            )

    def save_session(
        self,
        *,
        session_key: str,
        created_at: str,
        updated_at: str,
        metadata: dict[str, Any],
        messages: list[dict[str, Any]],
    ) -> None:
        channel, chat_id, session_id = self._split_session_key(session_key)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions(
                    session_key, channel, chat_id, session_id, created_at, updated_at, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_key) DO UPDATE SET
                    updated_at=excluded.updated_at,
                    metadata_json=excluded.metadata_json
                """,
                (
                    session_key,
                    channel,
                    chat_id,
                    session_id,
                    created_at,
                    updated_at,
                    json.dumps(metadata, ensure_ascii=True),
                ),
            )
            conn.execute("DELETE FROM messages WHERE session_key = ?", (session_key,))
            for item in messages:
                role = str(item.get("role", "")).strip()
                content = str(item.get("content", ""))
                timestamp = str(item.get("timestamp", "")).strip() or datetime.now(
                    timezone.utc
                ).isoformat()
                extra = {
                    key: value
                    for key, value in item.items()
                    if key not in {"role", "content", "timestamp"}
                }
                conn.execute(
                    """
                    INSERT INTO messages(session_key, role, content, timestamp, extra_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        session_key,
                        role,
                        content,
                        timestamp,
                        json.dumps(extra, ensure_ascii=True),
                    ),
                )

    def load_session(self, session_key: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            session_row = conn.execute(
                "SELECT * FROM sessions WHERE session_key = ?",
                (session_key,),
            ).fetchone()
            if session_row is None:
                return None

            rows = conn.execute(
                "SELECT role, content, timestamp, extra_json FROM messages WHERE session_key = ? ORDER BY id",
                (session_key,),
            ).fetchall()

        messages: list[dict[str, Any]] = []
        for row in rows:
            item = {
                "role": row["role"],
                "content": row["content"],
                "timestamp": row["timestamp"],
            }
            item.update(self._loads_json(row["extra_json"]))
            messages.append(item)

        return {
            "key": session_row["session_key"],
            "created_at": session_row["created_at"],
            "updated_at": session_row["updated_at"],
            "metadata": self._loads_json(session_row["metadata_json"]),
            "messages": messages,
        }

    def delete_session(self, session_key: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM sessions WHERE session_key = ?", (session_key,))
            return cursor.rowcount > 0

    def list_sessions(
        self,
        *,
        channel: Optional[str] = None,
        chat_id: Optional[str] = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        sql = "SELECT session_key, channel, chat_id, session_id, updated_at FROM sessions"
        where: list[str] = []
        params: list[Any] = []
        if channel:
            where.append("channel = ?")
            params.append(channel)
        if chat_id:
            where.append("chat_id = ?")
            params.append(chat_id)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY updated_at DESC LIMIT ?"
        params.append(max(1, int(limit)))
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def query_sessions(
        self,
        *,
        session_key: Optional[str] = None,
        keyword: Optional[str] = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        sql = """
            SELECT m.session_key, m.role, m.content, m.timestamp
            FROM messages m
            JOIN sessions s ON s.session_key = m.session_key
        """
        where: list[str] = []
        params: list[Any] = []
        if session_key:
            where.append("m.session_key = ?")
            params.append(session_key)
        if keyword:
            where.append("m.content LIKE ?")
            params.append(f"%{keyword}%")
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY m.id DESC LIMIT ?"
        params.append(max(1, int(limit)))

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def append_memory(
        self,
        *,
        memory_type: str,
        content: str,
        source: str,
        date_key: Optional[str] = None,
        created_at: Optional[str] = None,
    ) -> None:
        timestamp = created_at or datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO memory_entries(type, content, source, date_key, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (memory_type, content, source, date_key, timestamp),
            )

    def replace_memory(self, *, memory_type: str, entries: list[dict[str, str]]) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM memory_entries WHERE type = ?", (memory_type,))
            for entry in entries:
                conn.execute(
                    """
                    INSERT INTO memory_entries(type, content, source, date_key, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        memory_type,
                        entry.get("content", ""),
                        entry.get("source", "import"),
                        entry.get("date_key"),
                        entry.get("created_at")
                        or datetime.now(timezone.utc).isoformat(),
                    ),
                )

    def query_memory(
        self,
        *,
        memory_type: Optional[str] = None,
        date_key: Optional[str] = None,
        keyword: Optional[str] = None,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        sql = "SELECT id, type, content, source, date_key, created_at FROM memory_entries"
        where: list[str] = []
        params: list[Any] = []
        if memory_type:
            where.append("type = ?")
            params.append(memory_type)
        if date_key:
            where.append("date_key = ?")
            params.append(date_key)
        if keyword:
            where.append("content LIKE ?")
            params.append(f"%{keyword}%")
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, int(limit)))

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def record_exec_audit(self, payload: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO exec_audits(
                    timestamp, duration_ms, session_key, channel, chat_id, sender_id,
                    command, working_dir, timeout_seconds, status, exit_code, error,
                    policy_action, original_command, rewritten_command, output_file
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.get("timestamp", ""),
                    int(payload.get("duration_ms", 0) or 0),
                    payload.get("session_key"),
                    payload.get("channel"),
                    payload.get("chat_id"),
                    payload.get("sender_id"),
                    payload.get("command", ""),
                    payload.get("working_dir"),
                    payload.get("timeout_seconds"),
                    payload.get("status"),
                    payload.get("exit_code"),
                    payload.get("error"),
                    payload.get("policy_action"),
                    payload.get("original_command"),
                    payload.get("rewritten_command"),
                    payload.get("output_file"),
                ),
            )

    def query_exec_audits(
        self,
        *,
        session_key: Optional[str] = None,
        keyword: Optional[str] = None,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        sql = """
            SELECT id, timestamp, session_key, command, status, exit_code, output_file, error
            FROM exec_audits
        """
        where: list[str] = []
        params: list[Any] = []
        if session_key:
            where.append("session_key = ?")
            params.append(session_key)
        if keyword:
            where.append("(command LIKE ? OR error LIKE ?)")
            params.append(f"%{keyword}%")
            params.append(f"%{keyword}%")
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, int(limit)))
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def export_snapshot(self, *, limit: int = 500) -> dict[str, Any]:
        return {
            "sessions": self.query_sessions(limit=limit),
            "memory": self.query_memory(limit=limit),
            "exec_audits": self.query_exec_audits(limit=limit),
        }

    def _split_session_key(self, value: str) -> tuple[str, str, str]:
        parts = str(value or "").split(":", 2)
        if len(parts) == 1:
            return parts[0], "", "default"
        if len(parts) == 2:
            return parts[0], parts[1], "default"
        return parts[0], parts[1], parts[2]

    def _loads_json(self, raw: Any) -> dict[str, Any]:
        text = str(raw or "").strip()
        if not text:
            return {}
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            return {}
        return {}
