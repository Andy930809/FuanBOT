"""Shared access policy checks."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from fuanagent.config.schema import ControlPlaneConfig, DiscordConfig


@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    reason: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def check_discord_access(
    config: DiscordConfig,
    *,
    guild_id: str | None,
    channel_id: str | None,
    sender_id: str | None,
) -> AccessDecision:
    normalized_guild_id = _normalize_optional_id(guild_id)
    normalized_channel_id = _normalize_optional_id(channel_id)
    normalized_sender_id = _normalize_optional_id(sender_id)

    if config.allow_guilds and normalized_guild_id not in config.allow_guilds:
        return AccessDecision(
            allowed=False,
            reason="guild_not_allowed",
            details={"guild_id": normalized_guild_id or ""},
        )

    if config.allow_channels and normalized_channel_id not in config.allow_channels:
        return AccessDecision(
            allowed=False,
            reason="channel_not_allowed",
            details={"channel_id": normalized_channel_id or ""},
        )

    if config.allow_from and normalized_sender_id not in config.allow_from:
        return AccessDecision(
            allowed=False,
            reason="sender_not_allowed",
            details={"sender_id": normalized_sender_id or ""},
        )

    return AccessDecision(allowed=True)


def check_control_plane_token(config: ControlPlaneConfig, token: str | None) -> AccessDecision:
    expected = str(config.token or "").strip()
    provided = str(token or "").strip()
    if expected and provided != expected:
        return AccessDecision(allowed=False, reason="unauthorized")
    return AccessDecision(allowed=True)


def _normalize_optional_id(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    return normalized or None
