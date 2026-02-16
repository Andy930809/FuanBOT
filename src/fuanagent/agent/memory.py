"""Memory store for long-term and daily notes."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path


class MemoryStore:
    def __init__(self, workspace: Path) -> None:
        self.memory_dir = workspace / "memory"
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.memory_file = self.memory_dir / "MEMORY.md"

    def get_today_file(self) -> Path:
        today = datetime.now().strftime("%Y-%m-%d")
        return self.memory_dir / f"{today}.md"

    def read_today(self) -> str:
        path = self.get_today_file()
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def append_today(self, content: str) -> None:
        path = self.get_today_file()
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"\n{content}")

    def read_long_term(self) -> str:
        return self.memory_file.read_text(encoding="utf-8") if self.memory_file.exists() else ""

    def write_long_term(self, content: str) -> None:
        self.memory_file.write_text(content, encoding="utf-8")

    def append_long_term(self, content: str, source: str) -> None:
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
