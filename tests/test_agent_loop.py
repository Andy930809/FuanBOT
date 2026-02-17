from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

from fuanagent.agent.loop import AgentLoop
from fuanagent.bus import InboundMessage, MessageBus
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
        tool_messages = [m for m in messages if m.get("role") == "tool"]
        assert len(tool_messages) == 1
        assert tool_messages[0].get("tool_call_id") == "tool-1"
        assert tool_messages[0].get("name") == "write_file"
        return LLMResponse(content="done")


class NoCallProvider(LLMProvider):
    async def chat(self, messages, tools, model, max_tokens, temperature):
        raise AssertionError("LLM should not be called for this path")


class SlowExecProvider(LLMProvider):
    def __init__(self, command: str) -> None:
        self.command = command
        self.calls = 0

    async def chat(self, messages, tools, model, max_tokens, temperature):
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(
                content=None,
                tool_calls=[
                    ToolCallRequest(
                        id="tool-exec",
                        name="exec",
                        arguments={"command": self.command},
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


@pytest.mark.asyncio
async def test_agent_loop_memory_intent_writes_long_term_memory(tmp_path):
    provider = NoCallProvider()
    loop = AgentLoop(provider, workspace=tmp_path, model="gpt-5.2")

    result = await loop.process_direct("把 会议纪要模板 加入记忆", session_key="cli:test")
    assert "Saved to long-term memory" in result

    memory_path = tmp_path / "memory" / "MEMORY.md"
    assert memory_path.exists()
    memory_text = memory_path.read_text(encoding="utf-8")
    assert "会议纪要模板" in memory_text
    assert "source: cli:test" in memory_text


@pytest.mark.asyncio
async def test_agent_loop_memory_intent_supports_store_phrase(tmp_path):
    provider = NoCallProvider()
    loop = AgentLoop(provider, workspace=tmp_path, model="gpt-5.2")

    result = await loop.process_direct("请把 常用命令清单 存入记忆", session_key="cli:test2")
    assert "Saved to long-term memory" in result

    memory_path = tmp_path / "memory" / "MEMORY.md"
    memory_text = memory_path.read_text(encoding="utf-8")
    assert "常用命令清单" in memory_text
    assert "source: cli:test2" in memory_text


@pytest.mark.asyncio
async def test_agent_loop_reset_action_clears_session(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    provider = NoCallProvider()
    loop = AgentLoop(provider, workspace=tmp_path, model="gpt-5.2")

    session = loop.sessions.get_or_create("discord:chan")
    session.add_message("user", "hello")
    loop.sessions.save(session)
    assert (tmp_path / ".fuanagent" / "sessions" / "discord_chan.jsonl").exists()

    inbound = InboundMessage(
        channel="discord",
        sender_id="user",
        chat_id="chan",
        content="/reset",
        metadata={"action": "reset", "reply_to": "req-reset"},
    )
    outbound = await loop.process_inbound(inbound)

    assert outbound.content == "Conversation reset."
    assert outbound.reply_to == "req-reset"
    assert not (tmp_path / ".fuanagent" / "sessions" / "discord_chan.jsonl").exists()


@pytest.mark.asyncio
async def test_agent_loop_reset_only_clears_active_session(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    provider = NoCallProvider()
    loop = AgentLoop(provider, workspace=tmp_path, model="gpt-5.2")

    session_one = loop.sessions.get_or_create("discord:chan:s1")
    session_one.add_message("user", "hello s1")
    loop.sessions.save(session_one)
    session_two = loop.sessions.get_or_create("discord:chan:s2")
    session_two.add_message("user", "hello s2")
    loop.sessions.save(session_two)

    path_one = tmp_path / ".fuanagent" / "sessions" / "discord_chan_s1.jsonl"
    path_two = tmp_path / ".fuanagent" / "sessions" / "discord_chan_s2.jsonl"
    assert path_one.exists()
    assert path_two.exists()

    inbound = InboundMessage(
        channel="discord",
        sender_id="user",
        chat_id="chan",
        content="/reset",
        metadata={"action": "reset", "reply_to": "req-reset", "session_id": "s1"},
    )
    outbound = await loop.process_inbound(inbound)

    assert outbound.content == "Conversation reset."
    assert outbound.reply_to == "req-reset"
    assert not path_one.exists()
    assert path_two.exists()


@pytest.mark.asyncio
async def test_agent_loop_exec_approval_command_skips_llm(tmp_path):
    provider = NoCallProvider()
    loop = AgentLoop(provider, workspace=tmp_path, model="gpt-5.2")

    command = f'"{sys.executable}" -c "print(\'ok\')"'
    inbound = InboundMessage(
        channel="discord",
        sender_id="user",
        chat_id="chan",
        content=f"批准执行 {command}",
        metadata={},
    )
    outbound = await loop.process_inbound(inbound)

    assert "[Action] 执行工具: exec" in outbound.content
    assert "[Command]" in outbound.content
    assert "ok" in outbound.content


@pytest.mark.asyncio
async def test_agent_loop_exec_status_includes_wait_and_output_log(tmp_path):
    command = (
        f'"{sys.executable}" -c "import time; time.sleep(0.08); print(\'ok\')"'
    )
    provider = SlowExecProvider(command)
    loop = AgentLoop(
        provider,
        workspace=tmp_path,
        model="gpt-5.2",
        exec_wait_status_interval_seconds=0.02,
    )
    bus = MessageBus()
    loop._runtime_bus = bus

    inbound = InboundMessage(
        channel="discord",
        sender_id="user",
        chat_id="chan",
        content="run command",
        metadata={},
    )
    outbound = await loop.process_inbound(inbound)
    assert outbound.content == "done"

    events = []
    while not bus.outbound.empty():
        events.append(await asyncio.wait_for(bus.consume_outbound(), timeout=0.1))
    contents = [event.content for event in events]

    assert any("正在执行并等待命令结果" in content for content in contents)
    assert any("命令仍在执行" in content for content in contents)
    assert any("[OutputLog]" in content for content in contents)
