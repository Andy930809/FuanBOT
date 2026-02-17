from __future__ import annotations

import pytest

from fuanagent.bus import InboundMessage, MessageBus, OutboundMessage


@pytest.mark.asyncio
async def test_message_bus_roundtrip():
    bus = MessageBus()
    inbound = InboundMessage(
        channel="discord",
        sender_id="user",
        chat_id="chan",
        content="hello",
    )
    await bus.publish_inbound(inbound)
    got_inbound = await bus.consume_inbound()
    assert got_inbound.content == "hello"

    outbound = OutboundMessage(channel="discord", chat_id="chan", content="hi")
    await bus.publish_outbound(outbound)
    got_outbound = await bus.consume_outbound()
    assert got_outbound.content == "hi"


def test_inbound_message_session_key_with_session_id():
    inbound = InboundMessage(
        channel="discord",
        sender_id="user",
        chat_id="chan",
        content="hello",
        metadata={"session_id": "s1"},
    )
    assert inbound.session_key == "discord:chan:s1"


@pytest.mark.asyncio
async def test_message_bus_subscribe_outbound_all():
    bus = MessageBus()
    events = []

    async def capture(msg):
        events.append(msg.content)

    bus.subscribe_outbound_all(capture)
    await bus.publish_outbound(OutboundMessage(channel="discord", chat_id="chan", content="hello"))

    assert events == ["hello"]
