"""Spawn tool for background tasks."""

from __future__ import annotations

import json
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

    def spawn_with_policy(
        self,
        task: str,
        label: str = "",
        session_key: Optional[str] = None,
        reuse_if_running: bool = True,
    ) -> str:
        if not self._manager:
            return "Error: Subagent manager not configured"
        use_key = session_key or self._session_key
        if not use_key:
            return "Error: session_key not available"
        return self._manager.spawn(
            task,
            session_key=use_key,
            label=label,
            reuse_if_running=reuse_if_running,
        )

    def status(
        self,
        task_id: Optional[str] = None,
        include_done: bool = True,
        limit: int = 5,
    ) -> Dict[str, Any]:
        if not self._manager:
            return {"error": "Subagent manager not configured"}
        payload: Dict[str, Any] = {
            "active_count": int(self._manager.active_count()),
            "tasks": self._manager.list_tasks(include_done=include_done, limit=limit),
        }
        if task_id:
            payload["task"] = self._manager.get_result(task_id)
        return payload


class SpawnTool(Tool):
    name = "spawn"
    description = "Spawn a background task using a subagent"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "task": {"type": "string"},
            "label": {"type": "string"},
            "session_key": {"type": "string"},
            "reuse_if_running": {"type": "boolean"},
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
        reuse_if_running = kwargs.get("reuse_if_running", True)

        if not task:
            return "Error: task is required"

        task_id = self._adapter.spawn_with_policy(
            task,
            label=label,
            session_key=session_key,
            reuse_if_running=bool(reuse_if_running),
        )
        return f"Spawned: {task_id}"


class SubagentStatusTool(Tool):
    name = "subagent_status"
    description = "Get subagent running count, task statuses, and task result"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
            "include_done": {"type": "boolean"},
            "limit": {"type": "integer"},
        },
    }

    def __init__(self, adapter: SubagentAdapter) -> None:
        self._adapter = adapter

    async def execute(self, **kwargs: Any) -> str:
        task_id = kwargs.get("task_id")
        include_done = kwargs.get("include_done", True)
        limit = kwargs.get("limit", 5)
        try:
            parsed_limit = int(limit)
        except (TypeError, ValueError):
            parsed_limit = 5
        payload = self._adapter.status(
            task_id=task_id,
            include_done=bool(include_done),
            limit=max(1, min(parsed_limit, 50)),
        )
        return json.dumps(payload, ensure_ascii=False)
