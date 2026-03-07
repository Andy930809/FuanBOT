from __future__ import annotations

from fuanagent.access import check_control_plane_token, check_discord_access
from fuanagent.config.schema import ControlPlaneConfig, DiscordConfig


def test_check_discord_access_allows_when_no_allowlists() -> None:
    config = DiscordConfig.model_validate({})

    decision = check_discord_access(
        config,
        guild_id="guild-1",
        channel_id="channel-1",
        sender_id="user-1",
    )

    assert decision.allowed is True
    assert decision.reason == ""


def test_check_discord_access_denies_by_first_matching_rule() -> None:
    config = DiscordConfig.model_validate(
        {
            "allowGuilds": ["guild-1"],
            "allowChannels": ["channel-1"],
            "allowFrom": ["user-1"],
        }
    )

    guild_denied = check_discord_access(
        config,
        guild_id="guild-2",
        channel_id="channel-1",
        sender_id="user-1",
    )
    channel_denied = check_discord_access(
        config,
        guild_id="guild-1",
        channel_id="channel-2",
        sender_id="user-1",
    )
    sender_denied = check_discord_access(
        config,
        guild_id="guild-1",
        channel_id="channel-1",
        sender_id="user-2",
    )

    assert guild_denied.allowed is False
    assert guild_denied.reason == "guild_not_allowed"
    assert channel_denied.allowed is False
    assert channel_denied.reason == "channel_not_allowed"
    assert sender_denied.allowed is False
    assert sender_denied.reason == "sender_not_allowed"


def test_check_control_plane_token_allows_without_expected_token() -> None:
    config = ControlPlaneConfig.model_validate({"enabled": True, "token": None})

    decision = check_control_plane_token(config, None)

    assert decision.allowed is True


def test_check_control_plane_token_denies_bad_token() -> None:
    config = ControlPlaneConfig.model_validate({"enabled": True, "token": "secret"})

    decision = check_control_plane_token(config, "bad")

    assert decision.allowed is False
    assert decision.reason == "unauthorized"


def test_check_control_plane_token_allows_matching_token() -> None:
    config = ControlPlaneConfig.model_validate({"enabled": True, "token": "secret"})

    decision = check_control_plane_token(config, "secret")

    assert decision.allowed is True
