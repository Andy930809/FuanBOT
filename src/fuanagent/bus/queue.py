"""Async message bus queues."""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable, Dict, List

from .events import InboundMessage, OutboundMessage


class MessageBus:
    def __init__(self) -> None:
        self.inbound: asyncio.Queue[InboundMessage] = asyncio.Queue()
        self.outbound: asyncio.Queue[OutboundMessage] = asyncio.Queue()
        self._outbound_subscribers: Dict[str, List[Callable[[OutboundMessage], Awaitable[None]]]] = {}
        self._outbound_any_subscribers: List[Callable[[OutboundMessage], Awaitable[None]]] = []

    async def publish_inbound(self, msg: InboundMessage) -> None:
        await self.inbound.put(msg)

    async def consume_inbound(self) -> InboundMessage:
        return await self.inbound.get()

    async def publish_outbound(self, msg: OutboundMessage) -> None:
        await self.outbound.put(msg)
        await self._notify_subscribers(msg)

    async def consume_outbound(self) -> OutboundMessage:
        return await self.outbound.get()

    def subscribe_outbound(
        self,
        channel: str,
        callback: Callable[[OutboundMessage], Awaitable[None]],
    ) -> None:
        if channel not in self._outbound_subscribers:
            self._outbound_subscribers[channel] = []
        self._outbound_subscribers[channel].append(callback)

    def subscribe_outbound_all(
        self,
        callback: Callable[[OutboundMessage], Awaitable[None]],
    ) -> None:
        self._outbound_any_subscribers.append(callback)

    async def _notify_subscribers(self, msg: OutboundMessage) -> None:
        for callback in self._outbound_subscribers.get(msg.channel, []):
            await callback(msg)
        for callback in self._outbound_any_subscribers:
            await callback(msg)
