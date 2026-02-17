"""Channel manager."""

from __future__ import annotations

import asyncio
from typing import Dict

from fuanagent.bus import MessageBus, OutboundMessage

from .base import BaseChannel


class ChannelManager:
    def __init__(self, bus: MessageBus) -> None:
        self.bus = bus
        self._channels: Dict[str, BaseChannel] = {}
        self._running = False
        self._dispatch_task: asyncio.Task | None = None

    def register(self, channel: BaseChannel) -> None:
        self._channels[channel.name] = channel

    def channel_names(self) -> list[str]:
        return list(self._channels.keys())

    def get_channel(self, name: str) -> BaseChannel | None:
        return self._channels.get(name)

    async def start(self) -> None:
        self._running = True
        for channel in self._channels.values():
            await channel.start()
        self._dispatch_task = asyncio.create_task(self._dispatch_outbound())

    async def stop(self) -> None:
        self._running = False
        if self._dispatch_task:
            self._dispatch_task.cancel()
        for channel in self._channels.values():
            await channel.stop()

    async def _dispatch_outbound(self) -> None:
        while self._running:
            try:
                msg = await asyncio.wait_for(self.bus.consume_outbound(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

            await self._send_to_channel(msg)

    async def _send_to_channel(self, msg: OutboundMessage) -> None:
        if msg.channel == "*":
            for channel in self._channels.values():
                await channel.send(msg)
            return

        channel = self._channels.get(msg.channel)
        if channel:
            await channel.send(msg)
