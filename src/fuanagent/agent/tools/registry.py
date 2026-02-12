"""Tool registry."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .base import Tool


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def get_definitions(self) -> List[Dict[str, Any]]:
        return [tool.to_schema() for tool in self._tools.values()]

    async def execute(
        self, name: str, params: Dict[str, Any], context: Dict[str, Any] | None = None
    ) -> str:
        tool = self._tools.get(name)
        if not tool:
            return f"Error: Tool '{name}' not found"

        if context:
            set_context = getattr(tool, "set_context", None)
            if callable(set_context):
                set_context(context)
            set_session_key = getattr(tool, "set_session_key", None)
            if callable(set_session_key):
                set_session_key(context.get("session_key"))

        try:
            return await tool.execute(**params)
        except Exception as exc:
            return f"Error executing {name}: {exc}"
