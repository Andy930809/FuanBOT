"""Message bus event definitions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional

from fuanagent.routing import resolve_route


@dataclass
class InboundMessage:
    channel: str
    sender_id: str
    chat_id: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def session_key(self) -> str:
        route = resolve_route(
            channel=self.channel,
            chat_id=self.chat_id,
            metadata=self.metadata,
        )
        return route.session_key


@dataclass
class OutboundMessage:
    channel: str
    chat_id: str
    content: str
    reply_to: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
