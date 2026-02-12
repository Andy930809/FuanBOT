"""Channel base class."""

from __future__ import annotations

from abc import ABC, abstractmethod

from fuanagent.bus import MessageBus, OutboundMessage


class BaseChannel(ABC):
    name: str

    def __init__(self, bus: MessageBus) -> None:
        self.bus = bus

    @abstractmethod
    async def start(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def stop(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def send(self, msg: OutboundMessage) -> None:
        raise NotImplementedError
