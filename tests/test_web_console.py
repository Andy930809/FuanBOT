from __future__ import annotations

import pytest
from aiohttp import ClientSession

from fuanagent.bus import MessageBus, OutboundMessage
from fuanagent.config.schema import WebConsoleConfig
from fuanagent.web_console import WebConsoleService


@pytest.mark.asyncio
async def test_web_console_status_endpoint():
    bus = MessageBus()
    service = WebConsoleService(
        bus,
        WebConsoleConfig(
            enabled=True,
            host="127.0.0.1",
            port=0,
            path_prefix="",
        ),
        status_provider=lambda: {"channels": ["discord"], "discord_connected": True},
    )
    await service.start()

    try:
        base = f"http://127.0.0.1:{service.bound_port}"
        async with ClientSession() as session:
            async with session.get(f"{base}/api/status") as response:
                assert response.status == 200
                payload = await response.json()
                assert payload["gateway_online"] is True
                assert payload["channels"] == ["discord"]
                assert payload["discord_connected"] is True
                assert "recent_errors" in payload
    finally:
        await service.stop()


@pytest.mark.asyncio
async def test_web_console_collects_recent_errors_and_renders_html():
    bus = MessageBus()
    service = WebConsoleService(
        bus,
        WebConsoleConfig(
            enabled=True,
            host="127.0.0.1",
            port=0,
            path_prefix="",
        ),
    )
    await service.start()

    try:
        await bus.publish_outbound(
            OutboundMessage(
                channel="discord",
                chat_id="chan-1",
                content="Error: execution failed",
            )
        )
        base = f"http://127.0.0.1:{service.bound_port}"
        async with ClientSession() as session:
            async with session.get(f"{base}/api/status") as response:
                payload = await response.json()
                assert len(payload["recent_errors"]) == 1
                assert payload["recent_errors"][0]["channel"] == "discord"

            async with session.get(f"{base}/") as response:
                html = await response.text()
                assert "FuanBOT Runtime Status" in html
                assert "Recent Errors" in html
                assert "execution failed" in html
    finally:
        await service.stop()


@pytest.mark.asyncio
async def test_web_console_rejects_remote_host():
    bus = MessageBus()
    service = WebConsoleService(
        bus,
        WebConsoleConfig(
            enabled=True,
            host="0.0.0.0",
            port=0,
            path_prefix="",
        ),
    )

    with pytest.raises(ValueError, match="loopback"):
        await service.start()
