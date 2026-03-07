from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from fuanagent.bus import MessageBus
from fuanagent.agent.loop import AgentLoop
from fuanagent.agent.subagent import AgentFactory, SubagentManager
from fuanagent.providers.base import LLMResponse


class FakeAgent:
    def __init__(self):
        self.calls = []

    async def process_direct(self, prompt: str, session_key: str):
        self.calls.append((prompt, session_key))
        return "ok"


class SlowFakeAgent(FakeAgent):
    async def process_direct(self, prompt: str, session_key: str):
        self.calls.append((prompt, session_key))
        await asyncio.sleep(0.03)
        return "slow-ok"


class FailingFakeAgent(FakeAgent):
    async def process_direct(self, prompt: str, session_key: str):
        self.calls.append((prompt, session_key))
        await asyncio.sleep(0)
        raise RuntimeError("boom")


class HangingFakeAgent(FakeAgent):
    async def process_direct(self, prompt: str, session_key: str):
        self.calls.append((prompt, session_key))
        await asyncio.sleep(10)
        return "never"


class FakeFactory:
    def __init__(self, agent: FakeAgent):
        self._agent = agent

    def create(self):
        return self._agent


class DummyProvider:
    async def chat(self, messages, tools, model, max_tokens, temperature):
        return LLMResponse(content="unused")


@pytest.mark.asyncio
async def test_subagent_spawn_runs_task():
    agent = FakeAgent()
    manager = SubagentManager(FakeFactory(agent))
    task_id = manager.spawn("do it", session_key="cli:test")

    assert task_id.startswith("subagent-")

    await asyncio.sleep(0)
    assert agent.calls == [("do it", "cli:test")]


@pytest.mark.asyncio
async def test_subagent_reuse_running_task_by_label():
    agent = SlowFakeAgent()
    manager = SubagentManager(FakeFactory(agent))
    task_id_1 = manager.spawn("scan", session_key="cli:test", label="scan-dir")
    task_id_2 = manager.spawn("scan", session_key="cli:test", label="scan-dir")

    assert task_id_1 == task_id_2
    assert manager.active_count() == 1

    await asyncio.sleep(0.05)
    status = manager.status(task_id_1)
    assert status == "done"
    result = manager.get_result(task_id_1)
    assert result is not None
    assert result["result"] == "slow-ok"


@pytest.mark.asyncio
async def test_subagent_list_tasks_includes_result_preview():
    agent = FakeAgent()
    manager = SubagentManager(FakeFactory(agent))
    task_id = manager.spawn("collect", session_key="cli:test", label="collect")

    for _ in range(5):
        await asyncio.sleep(0)
        if manager.status(task_id) == "done":
            break
    items = manager.list_tasks(include_done=True, limit=5)
    assert items
    assert items[0]["task_id"] == task_id
    assert items[0]["status"] == "done"
    assert "ok" in items[0]["result_preview"]


@pytest.mark.asyncio
async def test_subagent_broadcasts_running_and_done_updates():
    agent = SlowFakeAgent()
    bus = MessageBus()
    manager = SubagentManager(FakeFactory(agent), status_interval_seconds=0.01)

    task_id = manager.spawn(
        "scan",
        session_key="discord:chan-1:s1",
        label="scan-dir",
        notify_context={
            "bus": bus,
            "channel": "discord",
            "chat_id": "chan-1",
        },
    )

    await asyncio.sleep(0.06)

    events = []
    while not bus.outbound.empty():
        events.append(await asyncio.wait_for(bus.consume_outbound(), timeout=0.1))

    assert manager.status(task_id) == "done"
    assert events
    assert any(event.metadata.get("status") == "running" for event in events)
    assert any(event.metadata.get("status") == "done" for event in events)
    assert any("[TaskId] subagent-" in event.content for event in events)
    assert any("[ResultPreview] slow-ok" in event.content for event in events)


@pytest.mark.asyncio
async def test_subagent_broadcasts_failure_update():
    agent = FailingFakeAgent()
    bus = MessageBus()
    manager = SubagentManager(FakeFactory(agent), status_interval_seconds=0.01)

    task_id = manager.spawn(
        "explode",
        session_key="discord:chan-1:s1",
        label="explode",
        notify_context={
            "bus": bus,
            "channel": "discord",
            "chat_id": "chan-1",
        },
    )

    await asyncio.sleep(0.03)

    events = []
    while not bus.outbound.empty():
        events.append(await asyncio.wait_for(bus.consume_outbound(), timeout=0.1))

    assert manager.status(task_id) == "failed"
    assert events
    assert events[-1].metadata.get("status") == "failed"
    assert events[-1].metadata.get("reason") == "error"
    assert events[-1].metadata.get("suggested_action")
    assert "[Error] boom" in events[-1].content
    assert "[SuggestedAction]" in events[-1].content


@pytest.mark.asyncio
async def test_subagent_broadcasts_cancelled_update():
    agent = HangingFakeAgent()
    bus = MessageBus()
    manager = SubagentManager(FakeFactory(agent), status_interval_seconds=0.01)

    task_id = manager.spawn(
        "cancel-me",
        session_key="discord:chan-1:s1",
        label="cancel-me",
        notify_context={
            "bus": bus,
            "channel": "discord",
            "chat_id": "chan-1",
        },
    )
    await asyncio.sleep(0.02)
    assert manager.cancel(task_id) is True
    await asyncio.sleep(0.03)

    events = []
    while not bus.outbound.empty():
        events.append(await asyncio.wait_for(bus.consume_outbound(), timeout=0.1))

    assert manager.status(task_id) == "cancelled"
    assert events
    assert events[-1].metadata.get("status") == "cancelled"
    assert events[-1].metadata.get("reason") == "cancelled"
    assert events[-1].metadata.get("suggested_action")
    assert "[Reason] cancelled" in events[-1].content
    assert "[SuggestedAction]" in events[-1].content


@pytest.mark.asyncio
async def test_subagent_broadcasts_timeout_update():
    agent = HangingFakeAgent()
    bus = MessageBus()
    manager = SubagentManager(FakeFactory(agent), status_interval_seconds=0.01)

    task_id = manager.spawn(
        "timeout-me",
        session_key="discord:chan-1:s1",
        label="timeout-me",
        timeout_seconds=0.01,
        notify_context={
            "bus": bus,
            "channel": "discord",
            "chat_id": "chan-1",
        },
    )
    await asyncio.sleep(0.05)

    events = []
    while not bus.outbound.empty():
        events.append(await asyncio.wait_for(bus.consume_outbound(), timeout=0.1))

    assert manager.status(task_id) == "failed"
    result = manager.get_result(task_id)
    assert result is not None
    assert result["reason"] == "timeout"
    assert result["timeout_seconds"] == 0.01
    assert events
    assert events[-1].metadata.get("status") == "failed"
    assert events[-1].metadata.get("reason") == "timeout"
    assert events[-1].metadata.get("suggested_action")
    assert "[Reason] timeout" in events[-1].content
    assert "Timed out after" in events[-1].content


def test_agent_factory_inherits_runtime_config(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    base = AgentLoop(
        provider=DummyProvider(),
        workspace=tmp_path / "workspace",
        model="gpt-5.2",
        max_iterations=9,
        max_tokens=1234,
        temperature=0.15,
        trace_enabled=True,
        trace_echo=False,
        web_enabled=True,
        web_search_endpoint="https://search.test",
        web_api_key="web-key",
        web_timeout_seconds=8,
        web_user_agent="RuntimeTest/1.0",
        exec_audit_enabled=False,
        exec_audit_path=str(tmp_path / "audit.jsonl"),
        exec_timeout_seconds=42,
        playwright_command_policy="block",
        exec_capture_full_output=False,
        exec_output_log_dir="logs/subagent_exec",
        exec_result_max_chars=1234,
        exec_wait_status_interval_seconds=4,
        exec_codex_evidence_required=False,
        storage_backend="sqlite",
        storage_sqlite_path=str(tmp_path / "data" / "bot.db"),
        storage_sqlite_journal_mode="DELETE",
        storage_sqlite_synchronous="FULL",
    )

    derived = AgentFactory(base).create()

    assert derived.provider is base.provider
    assert derived.workspace == base.workspace
    assert derived.model == base.model
    assert derived.max_iterations == base.max_iterations
    assert derived.max_tokens == base.max_tokens
    assert derived.temperature == base.temperature
    assert derived.trace.enabled is True
    assert derived.trace.echo is False
    assert derived.web_enabled is True
    assert derived.web_search_endpoint == "https://search.test"
    assert derived.web_api_key == "web-key"
    assert derived.web_timeout_seconds == 8
    assert derived.web_user_agent == "RuntimeTest/1.0"
    assert derived.exec_audit_enabled is False
    assert derived.exec_audit_path == str(tmp_path / "audit.jsonl")
    assert derived.exec_timeout_seconds == 42
    assert derived.playwright_command_policy == "block"
    assert derived.exec_capture_full_output is False
    assert derived.exec_output_log_dir == "logs/subagent_exec"
    assert derived.exec_result_max_chars == 1234
    assert derived.exec_wait_status_interval_seconds == 4
    assert derived.exec_codex_evidence_required is False
    assert derived.storage_backend == "sqlite"
    assert derived.sqlite_store is not None
    assert derived.sqlite_store.path == tmp_path / "data" / "bot.db"
    assert derived.storage_sqlite_journal_mode == "DELETE"
    assert derived.storage_sqlite_synchronous == "FULL"
