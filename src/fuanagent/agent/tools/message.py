"""Message tool implementation for current channel replies."""

from __future__ import annotations

from typing import Any, Dict

from fuanagent.bus import MessageBus, OutboundMessage

from .base import Tool


class MessageTool(Tool):
    name = "message"
    description = "Send a message to the current channel"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "content": {"type": "string"},
        },
        "required": ["content"],
    }

    def __init__(self) -> None:
        self._context: Dict[str, Any] = {}

    def set_context(self, context: Dict[str, Any]) -> None:
        self._context = context

    async def execute(self, content: str) -> str:
        bus = self._context.get("bus")
        channel = self._context.get("channel")
        chat_id = self._context.get("chat_id")

        if not isinstance(bus, MessageBus):
            return "Error: message tool is unavailable outside gateway runtime"
        if not isinstance(channel, str) or not isinstance(chat_id, str):
            return "Error: message tool requires current channel context"

        await bus.publish_outbound(
            OutboundMessage(
                channel=channel,
                chat_id=chat_id,
                content=content,
                metadata={
                    "source": "tool:message",
                    "session_key": self._context.get("session_key", ""),
                },
            )
        )
        return "OK: message sent"
