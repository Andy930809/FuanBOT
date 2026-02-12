"""Shell execution tool with safety checks."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any, Dict, Optional

from .base import Tool


class ExecTool(Tool):
    name = "exec"
    description = "Run a shell command within the workspace"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "command": {"type": "string"},
            "working_dir": {"type": "string"},
            "timeout_seconds": {"type": "integer"},
        },
        "required": ["command"],
    }

    def __init__(
        self,
        workspace: Path,
        timeout_seconds: int = 60,
        restrict_to_workspace: bool = True,
    ) -> None:
        self._workspace = workspace.expanduser().resolve()
        self._timeout_seconds = timeout_seconds
        self._restrict_to_workspace = restrict_to_workspace
        self._deny_patterns = [
            r"\brm\s+-[rf]{1,2}\b",
            r"\b(format|mkfs|diskpart)\b",
            r"\b(shutdown|reboot)\b",
            r":\(\)\s*\{.*\};\s*:",
        ]

    async def execute(
        self,
        command: str,
        working_dir: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> str:
        guard_error = self._guard_command(command)
        if guard_error:
            return guard_error

        cwd = self._resolve_working_dir(working_dir)
        timeout = timeout_seconds or self._timeout_seconds

        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            return f"Error: Timeout after {timeout}s"

        output = stdout.decode("utf-8", errors="replace")
        if stderr:
            output = f"{output}\nSTDERR:\n{stderr.decode('utf-8', errors='replace')}"

        if proc.returncode != 0:
            output = f"{output}\nExit code: {proc.returncode}".strip()

        return output.strip()

    def _guard_command(self, command: str) -> str | None:
        lowered = command.lower()
        for pattern in self._deny_patterns:
            if re.search(pattern, lowered):
                return "Error: Command blocked (dangerous pattern)"
        return None

    def _resolve_working_dir(self, working_dir: Optional[str]) -> Path:
        if not working_dir:
            return self._workspace

        candidate = Path(working_dir).expanduser()
        if not candidate.is_absolute():
            candidate = (self._workspace / candidate).resolve()
        else:
            candidate = candidate.resolve()

        if self._restrict_to_workspace:
            if candidate != self._workspace and self._workspace not in candidate.parents:
                raise ValueError("Working directory is outside the workspace")

        return candidate
