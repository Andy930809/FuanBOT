"""Context builder for agent messages."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from fuanagent.storage import SQLiteStore

from .memory import MemoryStore
from .skills import SkillsLoader


class ContextBuilder:
    def __init__(
        self,
        workspace: Path,
        storage_backend: str = "jsonl",
        sqlite_store: SQLiteStore | None = None,
    ) -> None:
        self.workspace = workspace
        memory_backend = "sqlite" if storage_backend == "sqlite" else "files"
        self.memory = MemoryStore(workspace, backend=memory_backend, sqlite_store=sqlite_store)
        builtin_skills = Path(__file__).resolve().parents[1] / "skills"
        self.skills = SkillsLoader(workspace, builtin_skills)

    def build_messages(
        self,
        history: List[Dict[str, Any]],
        current_message: str,
    ) -> List[Dict[str, Any]]:
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": self.build_system_prompt()},
        ]
        messages.extend(history)
        messages.append({"role": "user", "content": current_message})
        return messages

    def build_system_prompt(self) -> str:
        parts = [self._identity()]
        memory = self.memory.get_memory_context()
        if memory:
            parts.append(f"# Memory\n\n{memory}")
        always_skills = self.skills.get_always_skills()
        if always_skills:
            content = self.skills.load_skills_for_context(always_skills)
            if content:
                parts.append(f"# Active Skills\n\n{content}")

        skills_summary = self.skills.build_skills_summary()
        if skills_summary:
            parts.append(
                "# Skills\n\n"
                "The following skills extend your capabilities. "
                "Use read_file to load a skill's SKILL.md when needed.\n\n"
                f"{skills_summary}"
            )
        return "\n\n---\n\n".join(parts)

    def _identity(self) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return (
            "# fuanagent\n\n"
            "You are an AI assistant named FuanAgent.\n"
            "For browser automation commands, always use playwright-cli.\n"
            "Do not use python -m playwright or npx playwright.\n"
            "For follow-ups about subagents (result/status/count), use subagent_status before spawning new ones.\n"
            f"Current time: {now}\n"
            f"Workspace: {self.workspace}"
        )
