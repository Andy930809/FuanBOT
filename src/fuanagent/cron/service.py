"""Cron service for scheduled tasks."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, List, Optional

from croniter import croniter


logger = logging.getLogger("fuanagent.cron")


@dataclass
class CronTask:
    name: str
    schedule: str
    prompt: str
    session_key: str
    enabled: bool = True
    next_run: datetime = field(default_factory=datetime.now)


class CronService:
    def __init__(
        self,
        agent_loop: "AgentRunner",
        tasks: List[CronTask],
        now_fn: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._agent_loop = agent_loop
        self._tasks = tasks
        self._now_fn = now_fn
        self._running = False
        self._task: Optional[asyncio.Task] = None

        for cron_task in self._tasks:
            cron_task.next_run = self._compute_next_run(cron_task, self._now_fn())

    async def start(self) -> None:
        self._running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()

    async def run_due(self, now: Optional[datetime] = None) -> None:
        current = now or self._now_fn()
        for cron_task in self._tasks:
            if not cron_task.enabled:
                continue
            if cron_task.next_run <= current:
                logger.info("Cron task %s triggered", cron_task.name)
                await self._agent_loop.process_direct(
                    cron_task.prompt,
                    session_key=cron_task.session_key,
                )
                cron_task.next_run = self._compute_next_run(cron_task, current)

    async def _run(self) -> None:
        while self._running:
            await self.run_due()
            await asyncio.sleep(1)

    def _compute_next_run(self, cron_task: CronTask, base: datetime) -> datetime:
        iterator = croniter(cron_task.schedule, base)
        return iterator.get_next(datetime)


class AgentRunner:
    async def process_direct(self, content: str, session_key: str) -> str:
        raise NotImplementedError
