"""Session storage using JSONL compatibility files or SQLite."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fuanagent.storage import SQLiteStore


@dataclass
class Session:
    key: str
    messages: List[Dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_message(self, role: str, content: str, **kwargs: Any) -> None:
        self.messages.append(
            {
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat(),
                **kwargs,
            }
        )
        self.updated_at = datetime.now()

    def get_history(self, max_messages: int = 50) -> List[Dict[str, Any]]:
        recent = self.messages[-max_messages:]
        return [{"role": m["role"], "content": m["content"]} for m in recent]


class SessionManager:
    def __init__(
        self,
        backend: str = "jsonl",
        sqlite_store: SQLiteStore | None = None,
    ) -> None:
        self.backend = str(backend or "jsonl").strip().lower()
        self.sqlite_store = sqlite_store
        self.sessions_dir = Path.home() / ".fuanagent" / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, Session] = {}

    def _get_session_path(self, key: str) -> Path:
        safe_key = key.replace(":", "_").replace("/", "_")
        return self.sessions_dir / f"{safe_key}.jsonl"

    def load(self, key: str) -> Optional[Session]:
        if self.backend == "sqlite":
            return self._load_sqlite(key)

        return self._load_jsonl(key)

    def _load_jsonl(self, key: str) -> Optional[Session]:
        path = self._get_session_path(key)
        if not path.exists():
            return None

        messages: List[Dict[str, Any]] = []
        metadata: Dict[str, Any] = {}

        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                data = json.loads(line)
                if data.get("_type") == "metadata":
                    metadata = data
                else:
                    messages.append(data)

        if metadata:
            return Session(
                key=key,
                messages=messages,
                created_at=datetime.fromisoformat(metadata.get("created_at")),
                updated_at=datetime.fromisoformat(metadata.get("updated_at")),
                metadata=metadata.get("metadata", {}),
            )

        return Session(key=key, messages=messages)

    def _load_sqlite(self, key: str) -> Optional[Session]:
        if self.sqlite_store is None:
            raise RuntimeError("sqlite backend requires sqlite_store")
        payload = self.sqlite_store.load_session(key)
        if payload is None:
            return self._load_jsonl(key)
        return Session(
            key=key,
            messages=payload["messages"],
            created_at=datetime.fromisoformat(payload["created_at"]),
            updated_at=datetime.fromisoformat(payload["updated_at"]),
            metadata=payload["metadata"],
        )

    def get_or_create(self, key: str) -> Session:
        if key in self._cache:
            return self._cache[key]

        session = self.load(key)
        if session is None:
            session = Session(key=key)

        self._cache[key] = session
        return session

    def save(self, session: Session) -> None:
        if self.backend == "sqlite":
            if self.sqlite_store is None:
                raise RuntimeError("sqlite backend requires sqlite_store")
            self.sqlite_store.save_session(
                session_key=session.key,
                created_at=session.created_at.isoformat(),
                updated_at=session.updated_at.isoformat(),
                metadata=session.metadata,
                messages=session.messages,
            )
            return

        path = self._get_session_path(session.key)
        with path.open("w", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "_type": "metadata",
                        "created_at": session.created_at.isoformat(),
                        "updated_at": session.updated_at.isoformat(),
                        "metadata": session.metadata,
                    }
                )
                + "\n"
            )
            for message in session.messages:
                handle.write(json.dumps(message) + "\n")

    def delete(self, key: str) -> bool:
        self._cache.pop(key, None)
        if self.backend == "sqlite":
            if self.sqlite_store is None:
                raise RuntimeError("sqlite backend requires sqlite_store")
            deleted_sqlite = self.sqlite_store.delete_session(key)
            path = self._get_session_path(key)
            deleted_jsonl = False
            if path.exists():
                path.unlink()
                deleted_jsonl = True
            return deleted_sqlite or deleted_jsonl

        path = self._get_session_path(key)
        if not path.exists():
            return False
        path.unlink()
        return True
