"""Minimal route resolution for inbound sessions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class ResolvedRoute:
    channel: str
    chat_id: str
    session_id: str | None
    session_key: str


def build_session_key(channel: str, chat_id: str, session_id: str | None = None) -> str:
    normalized_channel = _normalize_token(channel)
    normalized_chat_id = _normalize_token(chat_id)
    normalized_session_id = _normalize_token(session_id)
    if normalized_session_id:
        return f"{normalized_channel}:{normalized_chat_id}:{normalized_session_id}"
    return f"{normalized_channel}:{normalized_chat_id}"


def resolve_route(
    *,
    channel: str,
    chat_id: str,
    metadata: Mapping[str, Any] | None = None,
    default_session_id: str | None = None,
) -> ResolvedRoute:
    normalized_channel = _normalize_token(channel)
    normalized_chat_id = _normalize_token(chat_id)
    payload = dict(metadata or {})
    session_id = _normalize_token(payload.get("session_id")) or _normalize_token(default_session_id)
    normalized_session_id = session_id or None
    return ResolvedRoute(
        channel=normalized_channel,
        chat_id=normalized_chat_id,
        session_id=normalized_session_id,
        session_key=build_session_key(
            normalized_channel,
            normalized_chat_id,
            normalized_session_id,
        ),
    )


def apply_route_metadata(
    metadata: Mapping[str, Any] | None,
    route: ResolvedRoute,
) -> dict[str, Any]:
    payload = dict(metadata or {})
    if route.session_id:
        payload["session_id"] = route.session_id
    else:
        payload.pop("session_id", None)
    return payload


def build_inbound_message(
    *,
    channel: str,
    sender_id: str,
    chat_id: str,
    content: str,
    metadata: Mapping[str, Any] | None = None,
    default_session_id: str | None = None,
):
    from fuanagent.bus import InboundMessage

    route = resolve_route(
        channel=channel,
        chat_id=chat_id,
        metadata=metadata,
        default_session_id=default_session_id,
    )
    return InboundMessage(
        channel=route.channel,
        sender_id=str(sender_id),
        chat_id=route.chat_id,
        content=content,
        metadata=apply_route_metadata(metadata, route),
    )


def _normalize_token(value: Any) -> str:
    return str(value or "").strip()
