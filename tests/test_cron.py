from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from fuanagent.cron import CronService, CronTask


class FakeRunner:
    def __init__(self) -> None:
        self.calls = []

    async def process_direct(self, content: str, session_key: str) -> str:
        self.calls.append((content, session_key))
        return "ok"


@pytest.mark.asyncio
async def test_cron_runs_due_task():
    base = datetime(2026, 1, 1, 0, 0, 0)
    runner = FakeRunner()
    task = CronTask(
        name="daily",
        schedule="* * * * *",
        prompt="ping",
        session_key="cron:test",
    )
    service = CronService(runner, [task], now_fn=lambda: base)

    await service.run_due(now=base + timedelta(minutes=1))
    assert runner.calls == [("ping", "cron:test")]
