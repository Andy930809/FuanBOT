"""Filesystem tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .base import Tool


class _WorkspaceTool(Tool):
    def __init__(self, workspace: Path) -> None:
        self._workspace = workspace.expanduser().resolve()

    def _resolve_path(self, path: str) -> Path:
        candidate = Path(path).expanduser()
        if not candidate.is_absolute():
            candidate = (self._workspace / candidate).resolve()
        else:
            candidate = candidate.resolve()

        if candidate != self._workspace and self._workspace not in candidate.parents:
            raise ValueError("Path is outside the workspace")

        return candidate


class ReadFileTool(_WorkspaceTool):
    name = "read_file"
    description = "Read a file from the workspace"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
        },
        "required": ["path"],
    }

    async def execute(self, path: str) -> str:
        file_path = self._resolve_path(path)
        if not file_path.exists():
            return f"Error: File not found: {path}"
        if file_path.is_dir():
            return f"Error: Path is a directory: {path}"
        return file_path.read_text(encoding="utf-8")


class WriteFileTool(_WorkspaceTool):
    name = "write_file"
    description = "Write a file within the workspace"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "content": {"type": "string"},
        },
        "required": ["path", "content"],
    }

    async def execute(self, path: str, content: str) -> str:
        file_path = self._resolve_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} bytes to {path}"


class EditFileTool(_WorkspaceTool):
    name = "edit_file"
    description = "Replace text in a file within the workspace"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "old_text": {"type": "string"},
            "new_text": {"type": "string"},
            "count": {"type": "integer"},
        },
        "required": ["path", "old_text", "new_text"],
    }

    async def execute(
        self, path: str, old_text: str, new_text: str, count: int | None = None
    ) -> str:
        file_path = self._resolve_path(path)
        if not file_path.exists():
            return f"Error: File not found: {path}"
        if file_path.is_dir():
            return f"Error: Path is a directory: {path}"

        content = file_path.read_text(encoding="utf-8")
        if old_text not in content:
            return "Error: Text to replace not found"

        replace_count = 1 if count is None else count
        if replace_count < 0:
            return "Error: count must be >= 0"

        if replace_count == 0:
            updated = content.replace(old_text, new_text)
        else:
            updated = content.replace(old_text, new_text, replace_count)

        file_path.write_text(updated, encoding="utf-8")
        return "OK"


class ListDirTool(_WorkspaceTool):
    name = "list_dir"
    description = "List files in a workspace directory"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "recursive": {"type": "boolean"},
            "max_entries": {"type": "integer"},
        },
        "required": [],
    }

    async def execute(
        self,
        path: str = ".",
        recursive: bool = False,
        max_entries: int = 200,
    ) -> str:
        dir_path = self._resolve_path(path)
        if not dir_path.exists():
            return f"Error: Path not found: {path}"
        if not dir_path.is_dir():
            return f"Error: Path is not a directory: {path}"

        entries: list[str] = []
        if recursive:
            for item in dir_path.rglob("*"):
                rel = item.relative_to(dir_path)
                suffix = "/" if item.is_dir() else ""
                entries.append(f"{rel}{suffix}")
                if len(entries) >= max_entries:
                    break
        else:
            for item in dir_path.iterdir():
                suffix = "/" if item.is_dir() else ""
                entries.append(f"{item.name}{suffix}")
                if len(entries) >= max_entries:
                    break

        entries.sort()
        return "\n".join(entries)
