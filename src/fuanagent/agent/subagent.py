"""Subagent manager for background tasks."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .loop import AgentLoop


logger = logging.getLogger("fuanagent.subagent")


@dataclass
class SubagentTask:
    task_id: str
    label: str
    session_key: str
    task: asyncio.Task[str]
    status: str = "running"
    result: str = ""
    error: str = ""


class SubagentManager:
    def __init__(self, agent_factory: "AgentFactory") -> None:
        self._agent_factory = agent_factory
        self._tasks: Dict[str, SubagentTask] = {}
        self._counter = 0

    def spawn(
        self,
        prompt: str,
        session_key: str,
        label: str = "",
        reuse_if_running: bool = True,
    ) -> str:
        if reuse_if_running:
            reused = self._find_running(session_key=session_key, label=label)
            if reused:
                return reused.task_id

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
        return task.status

    def cancel(self, task_id: str) -> bool:
        task = self._tasks.get(task_id)
        if not task:
            return False
        task.task.cancel()
        return True

    def active_count(self) -> int:
        return sum(1 for task in self._tasks.values() if not task.task.done())

    def list_tasks(self, include_done: bool = True, limit: int = 20) -> List[Dict[str, str]]:
        tasks = list(self._tasks.values())
        tasks.sort(
            key=lambda item: int(item.task_id.split("-")[-1]) if "-" in item.task_id else 0,
            reverse=True,
        )
        items: List[Dict[str, str]] = []
        for item in tasks:
            if not include_done and item.status != "running":
                continue
            result_preview = ""
            if item.result:
                result_preview = " ".join(item.result.split())[:200]
            payload = {
                "task_id": item.task_id,
                "label": item.label,
                "session_key": item.session_key,
                "status": item.status,
                "result_preview": result_preview,
                "error": item.error,
            }
            items.append(payload)
            if len(items) >= max(1, limit):
                break
        return items

    def get_result(self, task_id: str) -> Optional[Dict[str, str]]:
        task = self._tasks.get(task_id)
        if not task:
            return None
        return {
            "task_id": task.task_id,
            "label": task.label,
            "session_key": task.session_key,
            "status": task.status,
            "result": task.result,
            "error": task.error,
        }

    def _handle_done(self, task_id: str, task: asyncio.Task[str]) -> None:
        task_meta = self._tasks.get(task_id)
        if not task_meta:
            return
        try:
            task_meta.result = task.result()
            task_meta.status = "done"
        except asyncio.CancelledError:
            task_meta.status = "cancelled"
            logger.info("Subagent %s cancelled", task_id)
        except Exception as exc:
            task_meta.status = "failed"
            task_meta.error = str(exc)
            logger.error("Subagent %s failed: %s", task_id, exc)

    def _find_running(self, session_key: str, label: str) -> Optional[SubagentTask]:
        if not label:
            return None
        for item in self._tasks.values():
            if item.status != "running":
                continue
            if item.session_key == session_key and item.label == label:
                return item
        return None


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
