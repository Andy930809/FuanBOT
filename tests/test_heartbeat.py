from __future__ import annotations

import asyncio

import pytest

from fuanagent.bus import MessageBus
from fuanagent.heartbeat import HeartbeatConfig, HeartbeatService


class FakeSubagents:
    def active_count(self) -> int:
        return 0


@pytest.mark.asyncio
async def test_heartbeat_logs(caplog):
    bus = MessageBus()
    service = HeartbeatService(
        bus,
        FakeSubagents(),
        HeartbeatConfig(enabled=True, interval_seconds=0),
    )

    with caplog.at_level("INFO"):
        await service.start()
        await asyncio.sleep(0)
        await service.stop()

    assert any("Heartbeat" in record.message for record in caplog.records)
