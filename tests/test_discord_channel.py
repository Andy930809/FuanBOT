from __future__ import annotations

from types import SimpleNamespace

import pytest

from fuanagent.bus import MessageBus
from fuanagent.channels.discord.discord_channel import DiscordChannel
from fuanagent.channels.discord.discord_channel import (
    FuanAgentBot,
    _is_bot_mentioned,
    _strip_bot_mentions,
)
from fuanagent.config.schema import DiscordConfig


def _fake_message(content: str, mentioned_ids: list[str], guild: bool = True):
    return SimpleNamespace(
        content=content,
        mentions=[SimpleNamespace(id=item) for item in mentioned_ids],
        guild=SimpleNamespace(id="guild-1") if guild else None,
    )


def test_strip_bot_mentions():
    text = _strip_bot_mentions("<@42> hello <@!42>", "42")
    assert text == "hello"


def test_is_bot_mentioned():
    message = _fake_message("hi", ["7", "42"])
    assert _is_bot_mentioned(message, "42")


def test_resolve_message_content_requires_mention():
    bot = SimpleNamespace(
        config=DiscordConfig.model_validate({"mentionOnly": True}),
        user=SimpleNamespace(id="42"),
    )
    message = _fake_message("hello", [])
    resolved = FuanAgentBot._resolve_message_content(bot, message)
    assert resolved is None


def test_resolve_message_content_strips_mention():
    bot = SimpleNamespace(
        config=DiscordConfig.model_validate({"mentionOnly": True}),
        user=SimpleNamespace(id="42"),
    )
    message = _fake_message("<@42> hello", ["42"])
    resolved = FuanAgentBot._resolve_message_content(bot, message)
    assert resolved == "hello"


def test_resolve_message_content_direct_message():
    bot = SimpleNamespace(
        config=DiscordConfig.model_validate({"mentionOnly": True}),
        user=SimpleNamespace(id="42"),
    )
    message = _fake_message("hello dm", [], guild=False)
    resolved = FuanAgentBot._resolve_message_content(bot, message)
    assert resolved == "hello dm"


@pytest.mark.asyncio
async def test_resolve_channel_falls_back_to_fetch():
    fetched = SimpleNamespace(id=123)

    async def fake_fetch(channel_id: int):
        assert channel_id == 123
        return fetched

    channel = DiscordChannel(DiscordConfig.model_validate({}), MessageBus())
    channel.bot = SimpleNamespace(
        get_channel=lambda _channel_id: None,
        fetch_channel=fake_fetch,
    )

    resolved = await channel._resolve_channel("123")
    assert resolved is fetched
