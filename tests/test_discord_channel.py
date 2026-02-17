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


class DummyBot:
    DEFAULT_SESSION_ID = FuanAgentBot.DEFAULT_SESSION_ID
    get_active_session_id = FuanAgentBot.get_active_session_id
    create_channel_session = FuanAgentBot.create_channel_session
    switch_channel_session = FuanAgentBot.switch_channel_session
    list_channel_sessions = FuanAgentBot.list_channel_sessions
    touch_session = FuanAgentBot.touch_session
    _channel_key = FuanAgentBot._channel_key
    _ensure_session = FuanAgentBot._ensure_session
    _make_session_id = FuanAgentBot._make_session_id

    def __init__(self) -> None:
        self.active_session_by_channel = {}
        self.sessions_by_channel = {}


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


def test_session_state_uses_default_session():
    bot = DummyBot()

    active = bot.get_active_session_id("chan-1")
    sessions = bot.list_channel_sessions("chan-1")

    assert active == "default"
    assert len(sessions) == 1
    assert sessions[0].session_id == "default"


def test_session_state_create_session_generates_unique_ids():
    bot = DummyBot()

    first = bot.create_channel_session("chan-1", "Release Plan")
    second = bot.create_channel_session("chan-1", "Release Plan")

    assert first.session_id == "release-plan"
    assert second.session_id == "release-plan-2"
    assert bot.get_active_session_id("chan-1") == "release-plan-2"


def test_session_state_switch_validates_session_id():
    bot = DummyBot()

    with pytest.raises(ValueError):
        bot.switch_channel_session("chan-1", "   ")


def test_session_state_touch_moves_session_to_top():
    bot = DummyBot()
    bot.create_channel_session("chan-1", "alpha")
    beta = bot.create_channel_session("chan-1", "beta")
    bot.touch_session("chan-1", "alpha")

    sessions = bot.list_channel_sessions("chan-1")
    assert sessions[0].session_id == "alpha"
    assert any(item.session_id == beta.session_id for item in sessions)
