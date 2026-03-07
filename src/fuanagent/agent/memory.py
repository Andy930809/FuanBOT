"""Memory store for long-term and daily notes."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fuanagent.storage import SQLiteStore


class MemoryStore:
    def __init__(
        self,
        workspace: Path,
        backend: str = "files",
        sqlite_store: SQLiteStore | None = None,
    ) -> None:
        self.backend = str(backend or "files").strip().lower()
        self.sqlite_store = sqlite_store
        self.memory_dir = workspace / "memory"
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.memory_file = self.memory_dir / "MEMORY.md"

    def get_today_file(self) -> Path:
        today = datetime.now().strftime("%Y-%m-%d")
        return self.memory_dir / f"{today}.md"

    def read_today(self) -> str:
        if self.backend == "sqlite":
            if self.sqlite_store is None:
                raise RuntimeError("sqlite backend requires sqlite_store")
            date_key = datetime.now().strftime("%Y-%m-%d")
            rows = self.sqlite_store.query_memory(memory_type="daily", date_key=date_key, limit=500)
            rendered = self._render_memory_rows(reversed(rows))
            if rendered:
                return rendered
            return self._read_today_file()

        return self._read_today_file()

    def append_today(self, content: str) -> None:
        if self.backend == "sqlite":
            if self.sqlite_store is None:
                raise RuntimeError("sqlite backend requires sqlite_store")
            date_key = datetime.now().strftime("%Y-%m-%d")
            self.sqlite_store.append_memory(
                memory_type="daily",
                content=content,
                source="daily_note",
                date_key=date_key,
            )
            return

        path = self.get_today_file()
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"\n{content}")

    def read_long_term(self) -> str:
        if self.backend == "sqlite":
            if self.sqlite_store is None:
                raise RuntimeError("sqlite backend requires sqlite_store")
            rows = self.sqlite_store.query_memory(memory_type="long_term", limit=1000)
            rendered = self._render_memory_rows(reversed(rows))
            if rendered:
                return rendered
            return self._read_long_term_file()

        return self._read_long_term_file()

    def write_long_term(self, content: str) -> None:
        if self.backend == "sqlite":
            if self.sqlite_store is None:
                raise RuntimeError("sqlite backend requires sqlite_store")
            entries = []
            for line in content.splitlines():
                text = line.strip()
                if not text:
                    continue
                entries.append(
                    {
                        "content": text,
                        "source": "write_long_term",
                        "created_at": datetime.now().isoformat(),
                    }
                )
            self.sqlite_store.replace_memory(memory_type="long_term", entries=entries)
            return

        self.memory_file.write_text(content, encoding="utf-8")

    def append_long_term(self, content: str, source: str) -> None:
        if self.backend == "sqlite":
            if self.sqlite_store is None:
                raise RuntimeError("sqlite backend requires sqlite_store")
            self.sqlite_store.append_memory(
                memory_type="long_term",
                content=content,
                source=source,
            )
            return

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"- [{timestamp}] (source: {source}) {content}"
        existing = self.read_long_term().strip()
        updated = f"{existing}\n{line}".strip() if existing else line
        self.write_long_term(updated)

    def get_memory_context(self) -> str:
        parts: list[str] = []

        long_term = self.read_long_term()
        if long_term:
            parts.append("## Long-term Memory\n" + long_term)

        today = self.read_today()
        if today:
            parts.append("## Today's Notes\n" + today)

        return "\n\n".join(parts)

    def _render_memory_rows(self, rows) -> str:
        lines: list[str] = []
        for row in rows:
            timestamp = str(row.get("created_at", "")).replace("T", " ").replace("Z", "")
            source = str(row.get("source", ""))
            content = str(row.get("content", ""))
            lines.append(f"- [{timestamp}] (source: {source}) {content}")
        return "\n".join(lines).strip()

    def _read_today_file(self) -> str:
        path = self.get_today_file()
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def _read_long_term_file(self) -> str:
        return self.memory_file.read_text(encoding="utf-8") if self.memory_file.exists() else ""
