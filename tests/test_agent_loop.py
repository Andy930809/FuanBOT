from __future__ import annotations

import pytest

from fuanagent.agent.loop import AgentLoop
from fuanagent.bus import InboundMessage
from fuanagent.providers.base import LLMProvider, LLMResponse, ToolCallRequest


class FakeProvider(LLMProvider):
    def __init__(self) -> None:
        self.calls = 0

    async def chat(self, messages, tools, model, max_tokens, temperature):
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(
                content=None,
                tool_calls=[
                    ToolCallRequest(
                        id="tool-1",
                        name="write_file",
                        arguments={"path": "draft.txt", "content": "ok"},
                    )
                ],
            )
        return LLMResponse(content="done")


@pytest.mark.asyncio
async def test_agent_loop_tool_call(tmp_path):
    provider = FakeProvider()
    loop = AgentLoop(provider, workspace=tmp_path, model="glm-4.5")

    result = await loop.process_direct("write a file", session_key="cli:test")
    assert result == "done"
    assert (tmp_path / "draft.txt").read_text(encoding="utf-8") == "ok"


@pytest.mark.asyncio
async def test_agent_loop_process_inbound(tmp_path):
    provider = FakeProvider()
    loop = AgentLoop(provider, workspace=tmp_path, model="glm-4.5")

    inbound = InboundMessage(
        channel="discord",
        sender_id="user",
        chat_id="chan",
        content="write a file",
        metadata={"reply_to": "req-1"},
    )

    outbound = await loop.process_inbound(inbound)
    assert outbound.content == "done"
    assert outbound.reply_to == "req-1"
