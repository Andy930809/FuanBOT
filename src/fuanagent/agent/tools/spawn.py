"""Spawn tool for background tasks."""

from __future__ import annotations

from typing import Any, Dict, Optional

from .base import Tool


class SubagentAdapter:
    def __init__(self) -> None:
        self._manager = None
        self._session_key: Optional[str] = None

    def attach(self, manager: Any) -> None:
        self._manager = manager

    def set_session_key(self, session_key: str) -> None:
        self._session_key = session_key

    def spawn(self, task: str, label: str = "", session_key: Optional[str] = None) -> str:
        if not self._manager:
            return "Error: Subagent manager not configured"
        use_key = session_key or self._session_key
        if not use_key:
            return "Error: session_key not available"
        return self._manager.spawn(task, session_key=use_key, label=label)


class SpawnTool(Tool):
    name = "spawn"
    description = "Spawn a background task using a subagent"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "task": {"type": "string"},
            "label": {"type": "string"},
            "session_key": {"type": "string"},
        },
        "required": ["task"],
    }

    def __init__(self, adapter: SubagentAdapter) -> None:
        self._adapter = adapter

    def set_session_key(self, session_key: Optional[str]) -> None:
        if session_key:
            self._adapter.set_session_key(session_key)

    async def execute(self, **kwargs: Any) -> str:
        task = kwargs.get("task")
        label = kwargs.get("label", "")
        session_key = kwargs.get("session_key")

        if not task:
            return "Error: task is required"

        task_id = self._adapter.spawn(task, label=label, session_key=session_key)
        return f"Spawned: {task_id}"
