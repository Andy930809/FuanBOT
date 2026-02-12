"""Subagent manager for background tasks."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .loop import AgentLoop


logger = logging.getLogger("fuanagent.subagent")


@dataclass
class SubagentTask:
    task_id: str
    label: str
    session_key: str
    task: asyncio.Task[str]


class SubagentManager:
    def __init__(self, agent_factory: "AgentFactory") -> None:
        self._agent_factory = agent_factory
        self._tasks: Dict[str, SubagentTask] = {}
        self._counter = 0

    def spawn(self, prompt: str, session_key: str, label: str = "") -> str:
        self._counter += 1
        task_id = f"subagent-{self._counter}"
        agent = self._agent_factory.create()

        async def _run() -> str:
            return await agent.process_direct(prompt, session_key=session_key)

        task = asyncio.create_task(_run())
        task.add_done_callback(lambda t: self._handle_done(task_id, t))
        self._tasks[task_id] = SubagentTask(
            task_id=task_id,
            label=label,
            session_key=session_key,
            task=task,
        )
        return task_id

    def status(self, task_id: str) -> Optional[str]:
        task = self._tasks.get(task_id)
        if not task:
            return None
        if task.task.done():
            return "done"
        return "running"

    def cancel(self, task_id: str) -> bool:
        task = self._tasks.get(task_id)
        if not task:
            return False
        task.task.cancel()
        return True

    def active_count(self) -> int:
        return sum(1 for task in self._tasks.values() if not task.task.done())

    def _handle_done(self, task_id: str, task: asyncio.Task[str]) -> None:
        try:
            _ = task.result()
        except asyncio.CancelledError:
            logger.info("Subagent %s cancelled", task_id)
        except Exception as exc:
            logger.error("Subagent %s failed: %s", task_id, exc)


class AgentFactory:
    def __init__(self, base: "AgentLoop") -> None:
        self._base = base

    def create(self) -> "AgentLoop":
        from .loop import AgentLoop

        return AgentLoop(
            provider=self._base.provider,
            workspace=self._base.workspace,
            model=self._base.model,
            max_iterations=self._base.max_iterations,
            max_tokens=self._base.max_tokens,
            temperature=self._base.temperature,
        )
