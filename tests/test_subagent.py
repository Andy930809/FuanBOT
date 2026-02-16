from __future__ import annotations

import asyncio

import pytest

from fuanagent.agent.subagent import SubagentManager


class FakeAgent:
    def __init__(self):
        self.calls = []

    async def process_direct(self, prompt: str, session_key: str):
        self.calls.append((prompt, session_key))
        return "ok"


class SlowFakeAgent(FakeAgent):
    async def process_direct(self, prompt: str, session_key: str):
        self.calls.append((prompt, session_key))
        await asyncio.sleep(0.02)
        return "slow-ok"


class FakeFactory:
    def __init__(self, agent: FakeAgent):
        self._agent = agent

    def create(self):
        return self._agent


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
