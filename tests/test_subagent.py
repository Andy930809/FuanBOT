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
