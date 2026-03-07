"""WS control plane service."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional
from uuid import uuid4

from aiohttp import WSMsgType, web

from fuanagent.access import check_control_plane_token, is_loopback_host
from fuanagent.bus import MessageBus, OutboundMessage
from fuanagent.config.schema import ControlPlaneConfig
from fuanagent.routing import build_inbound_message


@dataclass
class ClientSubscription:
    channels: list[str]
    chat_id: Optional[str]


@dataclass
class ConnectedClient:
    client_id: str
    socket: web.WebSocketResponse
    authorized: bool
    subscription: Optional[ClientSubscription]


class ControlPlaneService:
    def __init__(
        self,
        bus: MessageBus,
        config: ControlPlaneConfig,
        status_provider: Optional[Callable[[], Dict[str, Any]]] = None,
    ) -> None:
        self._bus = bus
        self._config = config
        self._status_provider = status_provider
        self._clients: Dict[str, ConnectedClient] = {}
        self._started_at = datetime.now(timezone.utc)
        self._app = web.Application()
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None
        self._running = False
        self._bound_port = config.port

        self._app.router.add_get(self._config.path, self._handle_ws)

    @property
    def bound_port(self) -> int:
        return self._bound_port

    async def start(self) -> None:
        if not self._config.enabled:
            return
        if self._running:
            return
        if not is_loopback_host(self._config.host) and not str(self._config.token or "").strip():
            raise ValueError("Control plane requires a token when bound to a non-loopback host")
        self._running = True
        self._bus.subscribe_outbound_all(self._on_outbound)
        self._runner = web.AppRunner(self._app)
        await self._runner.setup()
        self._site = web.TCPSite(self._runner, host=self._config.host, port=self._config.port)
        await self._site.start()
        self._bound_port = self._resolve_bound_port(self._site)

    async def stop(self) -> None:
        if not self._running:
            return
        self._running = False

        clients = list(self._clients.values())
        self._clients.clear()
        for item in clients:
            await item.socket.close()

        if self._runner:
            await self._runner.cleanup()
            self._runner = None
            self._site = None

    async def _handle_ws(self, request: web.Request) -> web.StreamResponse:
        ws = web.WebSocketResponse(heartbeat=30)
        await ws.prepare(request)

        client_id = uuid4().hex
        client = ConnectedClient(
            client_id=client_id,
            socket=ws,
            authorized=not bool(self._config.token),
            subscription=None,
        )
        self._clients[client_id] = client

        try:
            async for message in ws:
                if message.type != WSMsgType.TEXT:
                    continue
                await self._handle_message(client, message.data)
        finally:
            self._clients.pop(client_id, None)

        return ws

    async def _handle_message(self, client: ConnectedClient, raw_text: str) -> None:
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError:
            await self._send_error(client, request_id=None, message="invalid_json")
            return

        request_id = payload.get("request_id")
        message_type = str(payload.get("type", "")).strip()
        body = payload.get("payload") or {}
        if not isinstance(body, dict):
            await self._send_error(client, request_id=request_id, message="invalid_payload")
            return

        if message_type == "connect":
            await self._handle_connect(client, request_id, body)
            return

        if not client.authorized:
            await self._send_error(client, request_id=request_id, message="unauthorized")
            return

        if message_type == "status":
            await self._send(
                client,
                {
                    "type": "status.ok",
                    "request_id": request_id,
                    "payload": self._build_status_payload(),
                },
            )
            return

        if message_type == "agent.run":
            await self._handle_agent_run(client, request_id, body)
            return

        if message_type == "events.subscribe":
            await self._handle_events_subscribe(client, request_id, body)
            return

        await self._send_error(client, request_id=request_id, message="unsupported_type")

    async def _handle_connect(
        self,
        client: ConnectedClient,
        request_id: Any,
        payload: Dict[str, Any],
    ) -> None:
        decision = check_control_plane_token(self._config, payload.get("token"))
        if not decision.allowed:
            await self._send_error(client, request_id=request_id, message="unauthorized")
            return
        client.authorized = True
        await self._send(
            client,
            {
                "type": "connect.ok",
                "request_id": request_id,
                "payload": {
                    "client_id": client.client_id,
                    "server_time": datetime.now(timezone.utc).isoformat(),
                },
            },
        )

    async def _handle_agent_run(
        self,
        client: ConnectedClient,
        request_id: Any,
        payload: Dict[str, Any],
    ) -> None:
        content = str(payload.get("content", "")).strip()
        if not content:
            await self._send_error(client, request_id=request_id, message="content_required")
            return

        channel = str(payload.get("channel", "discord")).strip() or "discord"
        chat_id = str(payload.get("chat_id", "control-plane")).strip() or "control-plane"
        sender_id = str(payload.get("sender_id", "control-plane")).strip() or "control-plane"
        metadata = payload.get("metadata") or {}
        if not isinstance(metadata, dict):
            metadata = {}
        if "session_id" in payload:
            metadata["session_id"] = str(payload.get("session_id", "")).strip()
        metadata["source"] = "control_plane"
        metadata["client_id"] = client.client_id

        inbound = build_inbound_message(
            channel=channel,
            sender_id=sender_id,
            chat_id=chat_id,
            content=content,
            metadata=metadata,
            default_session_id=str(payload.get("session_id", "")).strip() or None,
        )
        await self._bus.publish_inbound(inbound)
        await self._send(
            client,
            {
                "type": "agent.run.accepted",
                "request_id": request_id,
                "payload": {
                    "session_key": inbound.session_key,
                    "channel": channel,
                    "chat_id": chat_id,
                },
            },
        )

    async def _handle_events_subscribe(
        self,
        client: ConnectedClient,
        request_id: Any,
        payload: Dict[str, Any],
    ) -> None:
        channels = payload.get("channels")
        chat_id = payload.get("chat_id")

        normalized_channels: list[str] = []
        if isinstance(channels, list):
            for item in channels:
                value = str(item).strip()
                if value:
                    normalized_channels.append(value)
        elif isinstance(channels, str):
            value = channels.strip()
            if value:
                normalized_channels.append(value)

        normalized_chat_id: Optional[str] = None
        if chat_id is not None:
            value = str(chat_id).strip()
            if value:
                normalized_chat_id = value

        client.subscription = ClientSubscription(
            channels=normalized_channels,
            chat_id=normalized_chat_id,
        )
        await self._send(
            client,
            {
                "type": "events.subscribe.ok",
                "request_id": request_id,
                "payload": {
                    "channels": normalized_channels,
                    "chat_id": normalized_chat_id,
                },
            },
        )

    async def _on_outbound(self, msg: OutboundMessage) -> None:
        if not self._running:
            return

        for item in list(self._clients.values()):
            if not item.authorized:
                continue
            if not self._match_subscription(item.subscription, msg):
                continue
            await self._send(
                item,
                {
                    "type": "event.outbound",
                    "payload": {
                        "channel": msg.channel,
                        "chat_id": msg.chat_id,
                        "content": msg.content,
                        "reply_to": msg.reply_to,
                        "metadata": msg.metadata,
                    },
                },
            )

    def _match_subscription(
        self,
        subscription: Optional[ClientSubscription],
        msg: OutboundMessage,
    ) -> bool:
        if subscription is None:
            return False
        if subscription.channels and msg.channel not in subscription.channels:
            return False
        if subscription.chat_id and msg.chat_id != subscription.chat_id:
            return False
        return True

    async def _send_error(self, client: ConnectedClient, request_id: Any, message: str) -> None:
        await self._send(
            client,
            {
                "type": "error",
                "request_id": request_id,
                "payload": {"message": message},
            },
        )

    async def _send(self, client: ConnectedClient, payload: Dict[str, Any]) -> None:
        if client.socket.closed:
            return
        await client.socket.send_str(json.dumps(payload, ensure_ascii=True))

    def _build_status_payload(self) -> Dict[str, Any]:
        payload = {
            "inbound_queue": self._bus.inbound.qsize(),
            "outbound_queue": self._bus.outbound.qsize(),
            "ws_clients": len(self._clients),
            "started_at": self._started_at.isoformat(),
        }
        if self._status_provider:
            payload.update(self._status_provider())
        return payload

    def _resolve_bound_port(self, site: web.TCPSite) -> int:
        server = getattr(site, "_server", None)
        if server is None:
            return self._config.port
        sockets = getattr(server, "sockets", None) or []
        if not sockets:
            return self._config.port
        return int(sockets[0].getsockname()[1])
