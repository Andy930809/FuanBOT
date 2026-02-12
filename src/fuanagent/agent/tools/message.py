"""Message tool placeholder."""

from __future__ import annotations

from typing import Any, Dict

from .base import Tool


class MessageTool(Tool):
    name = "message"
    description = "Send a message to a user (placeholder)"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "content": {"type": "string"},
            "channel": {"type": "string"},
            "chat_id": {"type": "string"},
        },
        "required": ["content"],
    }

    async def execute(self, **_kwargs: Any) -> str:
        return "Not implemented: message tool will be available in Phase 3"
