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
