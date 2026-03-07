"""Subagent manager for background tasks."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from fuanagent.bus import MessageBus, OutboundMessage

if TYPE_CHECKING:
    from .loop import AgentLoop


logger = logging.getLogger("fuanagent.subagent")


class SubagentTimeoutError(RuntimeError):
    """Raised when a subagent exceeds its configured timeout."""


@dataclass
class SubagentTask:
    task_id: str
    label: str
    session_key: str
    task: asyncio.Task[str]
    status: str = "running"
    result: str = ""
    error: str = ""
    reason: str = ""
    suggested_action: str = ""
    timeout_seconds: float | None = None
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: str = ""
    notify_bus: MessageBus | None = None
    notify_channel: str = ""
    notify_chat_id: str = ""
    notify_task: asyncio.Task[None] | None = None


class SubagentManager:
    def __init__(
        self,
        agent_factory: "AgentFactory",
        status_interval_seconds: float = 15.0,
    ) -> None:
        self._agent_factory = agent_factory
        self._tasks: Dict[str, SubagentTask] = {}
        self._counter = 0
        self._status_interval_seconds = max(0.0, float(status_interval_seconds))

    def spawn(
        self,
        prompt: str,
        session_key: str,
        label: str = "",
        reuse_if_running: bool = True,
        timeout_seconds: float | None = None,
        notify_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        if reuse_if_running:
            reused = self._find_running(session_key=session_key, label=label)
            if reused:
                return reused.task_id

        self._counter += 1
        task_id = f"subagent-{self._counter}"
        agent = self._agent_factory.create()
        normalized_timeout = self._normalize_timeout_seconds(timeout_seconds)

        async def _run() -> str:
            if normalized_timeout is None:
                return await agent.process_direct(prompt, session_key=session_key)
            try:
                return await asyncio.wait_for(
                    agent.process_direct(prompt, session_key=session_key),
                    timeout=normalized_timeout,
                )
            except asyncio.TimeoutError as exc:
                raise SubagentTimeoutError(
                    f"Timed out after {normalized_timeout:g}s"
                ) from exc

        task = asyncio.create_task(_run())
        notify_bus, notify_channel, notify_chat_id = self._resolve_notify_target(notify_context)
        task_meta = SubagentTask(
            task_id=task_id,
            label=label,
            session_key=session_key,
            task=task,
            timeout_seconds=normalized_timeout,
            notify_bus=notify_bus,
            notify_channel=notify_channel,
            notify_chat_id=notify_chat_id,
        )
        if notify_bus is not None and self._status_interval_seconds > 0:
            task_meta.notify_task = asyncio.create_task(self._broadcast_running(task_id))

        self._tasks[task_id] = task_meta
        task.add_done_callback(lambda t: self._handle_done(task_id, t))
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

    def list_tasks(self, include_done: bool = True, limit: int = 20) -> List[Dict[str, Any]]:
        tasks = list(self._tasks.values())
        tasks.sort(
            key=lambda item: int(item.task_id.split("-")[-1]) if "-" in item.task_id else 0,
            reverse=True,
        )
        items: List[Dict[str, Any]] = []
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
                "reason": item.reason,
                "suggested_action": item.suggested_action,
            }
            if item.timeout_seconds is not None:
                payload["timeout_seconds"] = item.timeout_seconds
            items.append(payload)
            if len(items) >= max(1, limit):
                break
        return items

    def get_result(self, task_id: str) -> Optional[Dict[str, Any]]:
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
            "reason": task.reason,
            "suggested_action": task.suggested_action,
            "started_at": task.started_at,
            "finished_at": task.finished_at,
            "timeout_seconds": task.timeout_seconds,
        }

    def _handle_done(self, task_id: str, task: asyncio.Task[str]) -> None:
        task_meta = self._tasks.get(task_id)
        if not task_meta:
            return
        if task_meta.notify_task:
            task_meta.notify_task.cancel()
        task_meta.finished_at = datetime.now(timezone.utc).isoformat()
        try:
            task_meta.result = task.result()
            task_meta.status = "done"
            task_meta.reason = "completed"
        except asyncio.CancelledError:
            task_meta.status = "cancelled"
            task_meta.reason = "cancelled"
            task_meta.error = "Cancelled by caller"
            task_meta.suggested_action = self._suggested_action_for(task_meta)
            logger.info("Subagent %s cancelled", task_id)
        except SubagentTimeoutError as exc:
            task_meta.status = "failed"
            task_meta.reason = "timeout"
            task_meta.error = str(exc)
            task_meta.suggested_action = self._suggested_action_for(task_meta)
            logger.warning("Subagent %s timed out: %s", task_id, exc)
        except Exception as exc:
            task_meta.status = "failed"
            task_meta.error = str(exc)
            task_meta.reason = "error"
            task_meta.suggested_action = self._suggested_action_for(task_meta)
            logger.error("Subagent %s failed: %s", task_id, exc)
        self._emit_notification(task_meta)

    def _normalize_timeout_seconds(self, timeout_seconds: float | None) -> float | None:
        if timeout_seconds is None:
            return None
        try:
            normalized = float(timeout_seconds)
        except (TypeError, ValueError):
            return None
        if normalized <= 0:
            return None
        return normalized

    def _find_running(self, session_key: str, label: str) -> Optional[SubagentTask]:
        if not label:
            return None
        for item in self._tasks.values():
            if item.status != "running":
                continue
            if item.session_key == session_key and item.label == label:
                return item
        return None

    def _resolve_notify_target(
        self,
        notify_context: Optional[Dict[str, Any]],
    ) -> tuple[MessageBus | None, str, str]:
        if not isinstance(notify_context, dict):
            return None, "", ""
        bus = notify_context.get("bus")
        channel = notify_context.get("channel")
        chat_id = notify_context.get("chat_id")
        if not isinstance(bus, MessageBus):
            return None, "", ""
        if not isinstance(channel, str) or not channel:
            return None, "", ""
        if not isinstance(chat_id, str) or not chat_id:
            return None, "", ""
        return bus, channel, chat_id

    async def _broadcast_running(self, task_id: str) -> None:
        try:
            while True:
                await asyncio.sleep(self._status_interval_seconds)
                task_meta = self._tasks.get(task_id)
                if not task_meta or task_meta.task.done():
                    return
                await self._publish_notification(task_meta)
        except asyncio.CancelledError:
            return

    def _emit_notification(self, task_meta: SubagentTask) -> None:
        if task_meta.notify_bus is None:
            return
        asyncio.create_task(self._publish_notification(task_meta))

    async def _publish_notification(self, task_meta: SubagentTask) -> None:
        bus = task_meta.notify_bus
        if bus is None:
            return
        await bus.publish_outbound(
            OutboundMessage(
                channel=task_meta.notify_channel,
                chat_id=task_meta.notify_chat_id,
                content=self._format_notification(task_meta),
                metadata={
                    "source": "subagent_status",
                    "task_id": task_meta.task_id,
                    "session_key": task_meta.session_key,
                    "label": task_meta.label,
                    "status": task_meta.status,
                    "reason": task_meta.reason,
                    "error": task_meta.error,
                    "suggested_action": task_meta.suggested_action,
                    "result_preview": self._result_preview(task_meta),
                    "timeout_seconds": task_meta.timeout_seconds,
                },
            )
        )

    def _format_notification(self, task_meta: SubagentTask) -> str:
        lines = [
            "[Subagent]",
            f"[TaskId] {task_meta.task_id}",
            f"[Session] {task_meta.session_key}",
            f"[Status] {task_meta.status}",
        ]
        if task_meta.label:
            lines.append(f"[Label] {task_meta.label}")
        preview = self._result_preview(task_meta)
        if task_meta.status == "running":
            lines.append("[Progress] Background task is still running.")
            if task_meta.timeout_seconds is not None:
                lines.append(f"[TimeoutSeconds] {task_meta.timeout_seconds:g}")
        elif preview:
            lines.append(f"[ResultPreview] {preview}")
        if task_meta.reason and task_meta.reason != "completed":
            lines.append(f"[Reason] {task_meta.reason}")
        if task_meta.error:
            lines.append(f"[Error] {task_meta.error[:240]}")
        if task_meta.suggested_action:
            lines.append(f"[SuggestedAction] {task_meta.suggested_action}")
        return "\n".join(lines)

    def _result_preview(self, task_meta: SubagentTask) -> str:
        text = " ".join((task_meta.result or "").split())
        return text[:200]

    def _suggested_action_for(self, task_meta: SubagentTask) -> str:
        if task_meta.reason == "timeout":
            return (
                "Retry with a smaller task scope or a larger timeout_seconds, then inspect details via subagent_status."
            )
        if task_meta.reason == "cancelled":
            return "Use subagent_status to confirm the latest state before respawning the task."
        if task_meta.reason == "error":
            return "Check the error via subagent_status and fix the prompt or runtime inputs before retrying."
        return ""


class AgentFactory:
    def __init__(self, base: "AgentLoop") -> None:
        self._base = base

    def create(self) -> "AgentLoop":
        return self._base.clone_for_subagent()
