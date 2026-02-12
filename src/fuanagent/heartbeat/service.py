"""Heartbeat logging service."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

from fuanagent.bus import MessageBus


logger = logging.getLogger("fuanagent.heartbeat")


@dataclass
class HeartbeatConfig:
    enabled: bool = True
    interval_seconds: int = 60


class HeartbeatService:
    def __init__(
        self,
        bus: MessageBus,
        subagent_manager: "SubagentStatus",
        config: HeartbeatConfig,
    ) -> None:
        self._bus = bus
        self._subagents = subagent_manager
        self._config = config
        self._task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self) -> None:
        if not self._config.enabled:
            return
        self._running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()

    async def _run(self) -> None:
        while self._running:
            logger.info(
                "Heartbeat inbound=%s outbound=%s subagents=%s",
                self._bus.inbound.qsize(),
                self._bus.outbound.qsize(),
                self._subagents.active_count(),
            )
            await asyncio.sleep(self._config.interval_seconds)


class SubagentStatus:
    def active_count(self) -> int:
        raise NotImplementedError
