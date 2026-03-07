from __future__ import annotations

from fuanagent.routing import build_inbound_message, build_session_key, resolve_route


def test_build_session_key_without_session_id():
    assert build_session_key("discord", "chan-1") == "discord:chan-1"


def test_build_session_key_with_session_id():
    assert build_session_key("discord", "chan-1", "s1") == "discord:chan-1:s1"


def test_resolve_route_uses_metadata_session_id_first():
    route = resolve_route(
        channel="discord",
        chat_id="chan-1",
        metadata={"session_id": "s1"},
        default_session_id="default",
    )

    assert route.channel == "discord"
    assert route.chat_id == "chan-1"
    assert route.session_id == "s1"
    assert route.session_key == "discord:chan-1:s1"


def test_resolve_route_falls_back_to_default_session_id():
    route = resolve_route(
        channel="discord",
        chat_id="chan-1",
        metadata={"source": "discord"},
        default_session_id="default",
    )

    assert route.session_id == "default"
    assert route.session_key == "discord:chan-1:default"


def test_build_inbound_message_applies_default_route_metadata():
    inbound = build_inbound_message(
        channel="discord",
        sender_id="user-1",
        chat_id="chan-1",
        content="hello",
        metadata={"source": "discord"},
        default_session_id="s1",
    )

    assert inbound.metadata["session_id"] == "s1"
    assert inbound.session_key == "discord:chan-1:s1"


def test_build_inbound_message_preserves_channel_only_route_when_session_missing():
    inbound = build_inbound_message(
        channel="discord",
        sender_id="user-1",
        chat_id="chan-1",
        content="hello",
        metadata={"source": "discord", "session_id": "   "},
    )

    assert "session_id" not in inbound.metadata
    assert inbound.session_key == "discord:chan-1"
