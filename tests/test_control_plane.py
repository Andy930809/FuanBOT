from __future__ import annotations

import asyncio

import pytest
from aiohttp import ClientSession, WSMsgType

from fuanagent.bus import MessageBus, OutboundMessage
from fuanagent.config.schema import ControlPlaneConfig
from fuanagent.control_plane import ControlPlaneService


async def _recv_json(ws, timeout: float = 1.0):
    message = await asyncio.wait_for(ws.receive(), timeout=timeout)
    assert message.type == WSMsgType.TEXT
    return message.json()


@pytest.mark.asyncio
async def test_control_plane_requires_connect_when_token_enabled():
    bus = MessageBus()
    service = ControlPlaneService(
        bus,
        ControlPlaneConfig(
            enabled=True,
            host="127.0.0.1",
            port=0,
            path="/ws",
            token="secret-token",
        ),
    )
    await service.start()

    try:
        url = f"http://127.0.0.1:{service.bound_port}/ws"
        async with ClientSession() as session:
            async with session.ws_connect(url) as ws:
                await ws.send_json({"type": "status", "request_id": "r1"})
                status_error = await _recv_json(ws)
                assert status_error["type"] == "error"
                assert status_error["payload"]["message"] == "unauthorized"

                await ws.send_json(
                    {
                        "type": "connect",
                        "request_id": "r2",
                        "payload": {"token": "bad-token"},
                    }
                )
                connect_error = await _recv_json(ws)
                assert connect_error["type"] == "error"
                assert connect_error["payload"]["message"] == "unauthorized"

                await ws.send_json(
                    {
                        "type": "connect",
                        "request_id": "r3",
                        "payload": {"token": "secret-token"},
                    }
                )
                connected = await _recv_json(ws)
                assert connected["type"] == "connect.ok"
                assert connected["request_id"] == "r3"

                await ws.send_json({"type": "status", "request_id": "r4"})
                status_ok = await _recv_json(ws)
                assert status_ok["type"] == "status.ok"
                assert status_ok["payload"]["ws_clients"] >= 1
    finally:
        await service.stop()


@pytest.mark.asyncio
async def test_control_plane_agent_run_publishes_inbound():
    bus = MessageBus()
    service = ControlPlaneService(
        bus,
        ControlPlaneConfig(
            enabled=True,
            host="127.0.0.1",
            port=0,
            path="/ws",
            token=None,
        ),
    )
    await service.start()

    try:
        url = f"http://127.0.0.1:{service.bound_port}/ws"
        async with ClientSession() as session:
            async with session.ws_connect(url) as ws:
                await ws.send_json(
                    {
                        "type": "agent.run",
                        "request_id": "run-1",
                        "payload": {
                            "channel": "discord",
                            "chat_id": "chan-1",
                            "sender_id": "user-1",
                            "session_id": "s1",
                            "content": "hello from ws",
                        },
                    }
                )
                accepted = await _recv_json(ws)
                assert accepted["type"] == "agent.run.accepted"
                assert accepted["payload"]["session_key"] == "discord:chan-1:s1"

                inbound = await asyncio.wait_for(bus.consume_inbound(), timeout=1.0)
                assert inbound.content == "hello from ws"
                assert inbound.sender_id == "user-1"
                assert inbound.metadata["source"] == "control_plane"
                assert inbound.session_key == "discord:chan-1:s1"
    finally:
        await service.stop()


@pytest.mark.asyncio
async def test_control_plane_events_subscribe_receives_outbound_events():
    bus = MessageBus()
    service = ControlPlaneService(
        bus,
        ControlPlaneConfig(
            enabled=True,
            host="127.0.0.1",
            port=0,
            path="/ws",
            token=None,
        ),
    )
    await service.start()

    try:
        url = f"http://127.0.0.1:{service.bound_port}/ws"
        async with ClientSession() as session:
            async with session.ws_connect(url) as ws:
                await ws.send_json(
                    {
                        "type": "events.subscribe",
                        "request_id": "sub-1",
                        "payload": {"channels": ["discord"], "chat_id": "chan-1"},
                    }
                )
                subscribed = await _recv_json(ws)
                assert subscribed["type"] == "events.subscribe.ok"
                assert subscribed["request_id"] == "sub-1"

                await bus.publish_outbound(
                    OutboundMessage(
                        channel="discord",
                        chat_id="chan-1",
                        content="event payload",
                    )
                )
                event = await _recv_json(ws)
                assert event["type"] == "event.outbound"
                assert event["payload"]["content"] == "event payload"

                await bus.publish_outbound(
                    OutboundMessage(
                        channel="discord",
                        chat_id="chan-2",
                        content="ignored",
                    )
                )
                with pytest.raises(asyncio.TimeoutError):
                    await ws.receive(timeout=0.2)
    finally:
        await service.stop()


@pytest.mark.asyncio
async def test_control_plane_rejects_remote_host_without_token():
    bus = MessageBus()
    service = ControlPlaneService(
        bus,
        ControlPlaneConfig(
            enabled=True,
            host="0.0.0.0",
            port=0,
            path="/ws",
            token=None,
        ),
    )

    with pytest.raises(ValueError, match="requires a token"):
        await service.start()
