"""Read-only web console service."""

from __future__ import annotations

import html
from collections import deque
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, Optional

from aiohttp import web

from fuanagent.access import is_loopback_host
from fuanagent.bus import MessageBus, OutboundMessage
from fuanagent.config.schema import WebConsoleConfig


class WebConsoleService:
    def __init__(
        self,
        bus: MessageBus,
        config: WebConsoleConfig,
        status_provider: Optional[Callable[[], Dict[str, Any]]] = None,
    ) -> None:
        self._bus = bus
        self._config = config
        self._status_provider = status_provider
        self._started_at = datetime.now(timezone.utc)
        self._recent_errors: Deque[Dict[str, Any]] = deque(maxlen=20)
        self._app = web.Application()
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None
        self._running = False
        self._bound_port = config.port

        prefix = self._normalize_prefix(config.path_prefix)
        self._app.router.add_get(f"{prefix}/", self._handle_index)
        self._app.router.add_get(f"{prefix}/api/status", self._handle_status)

    @property
    def bound_port(self) -> int:
        return self._bound_port

    async def start(self) -> None:
        if not self._config.enabled:
            return
        if self._running:
            return
        if not is_loopback_host(self._config.host):
            raise ValueError("Web console may only bind to loopback hosts")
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
        if self._runner:
            await self._runner.cleanup()
            self._runner = None
            self._site = None

    async def _on_outbound(self, msg: OutboundMessage) -> None:
        if not self._running:
            return
        content = (msg.content or "").strip()
        if not self._looks_like_error(content):
            return
        self._recent_errors.appendleft(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "channel": msg.channel,
                "chat_id": msg.chat_id,
                "content": content[:240],
            }
        )

    async def _handle_status(self, _: web.Request) -> web.Response:
        return web.json_response(self._build_status_payload())

    async def _handle_index(self, _: web.Request) -> web.Response:
        payload = self._build_status_payload()
        html_content = self._render_html(payload)
        return web.Response(text=html_content, content_type="text/html")

    def _build_status_payload(self) -> Dict[str, Any]:
        payload = {
            "gateway_online": self._running,
            "started_at": self._started_at.isoformat(),
            "inbound_queue": self._bus.inbound.qsize(),
            "outbound_queue": self._bus.outbound.qsize(),
            "recent_errors": list(self._recent_errors),
        }
        if self._status_provider:
            payload.update(self._status_provider())
        return payload

    def _looks_like_error(self, content: str) -> bool:
        lowered = content.lower()
        return (
            "error" in lowered
            or "failed" in lowered
            or "timeout" in lowered
            or "[error]" in lowered
        )

    def _render_html(self, payload: Dict[str, Any]) -> str:
        errors = payload.get("recent_errors") or []
        rows = []
        for item in errors:
            timestamp = html.escape(str(item.get("timestamp", "")))
            channel = html.escape(str(item.get("channel", "")))
            chat_id = html.escape(str(item.get("chat_id", "")))
            content = html.escape(str(item.get("content", "")))
            rows.append(
                "<tr>"
                f"<td>{timestamp}</td>"
                f"<td>{channel}</td>"
                f"<td>{chat_id}</td>"
                f"<td>{content}</td>"
                "</tr>"
            )
        table_rows = "".join(rows) if rows else "<tr><td colspan='4'>No recent errors</td></tr>"

        channels = payload.get("channels", [])
        channels_text = ", ".join(str(item) for item in channels) if channels else "-"
        discord_connected = payload.get("discord_connected")
        discord_text = "unknown" if discord_connected is None else str(bool(discord_connected)).lower()
        started_at = html.escape(str(payload.get("started_at", "")))
        inbound = html.escape(str(payload.get("inbound_queue", 0)))
        outbound = html.escape(str(payload.get("outbound_queue", 0)))
        gateway = html.escape(str(bool(payload.get("gateway_online", False))).lower())
        channels_html = html.escape(channels_text)

        return (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<meta http-equiv='refresh' content='5'>"
            "<title>FuanBOT Status</title>"
            "<style>"
            "body{font-family:Segoe UI,Arial,sans-serif;margin:24px;background:#f5f7fb;color:#111827;}"
            "h1{margin:0 0 12px;font-size:24px;}"
            ".grid{display:grid;grid-template-columns:repeat(2,minmax(220px,1fr));gap:10px;margin-bottom:16px;}"
            ".card{background:#fff;border:1px solid #dbe2ea;border-radius:8px;padding:10px;}"
            "table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #dbe2ea;}"
            "th,td{border:1px solid #dbe2ea;padding:8px;text-align:left;font-size:13px;}"
            "th{background:#f0f4f8;}"
            "</style></head><body>"
            "<h1>FuanBOT Runtime Status</h1>"
            "<div class='grid'>"
            f"<div class='card'><strong>gateway_online</strong><br>{gateway}</div>"
            f"<div class='card'><strong>discord_connected</strong><br>{discord_text}</div>"
            f"<div class='card'><strong>inbound_queue</strong><br>{inbound}</div>"
            f"<div class='card'><strong>outbound_queue</strong><br>{outbound}</div>"
            f"<div class='card'><strong>channels</strong><br>{channels_html}</div>"
            f"<div class='card'><strong>started_at</strong><br>{started_at}</div>"
            "</div>"
            "<h2>Recent Errors</h2>"
            "<table><thead><tr>"
            "<th>timestamp</th><th>channel</th><th>chat_id</th><th>content</th>"
            "</tr></thead><tbody>"
            f"{table_rows}"
            "</tbody></table>"
            "</body></html>"
        )

    def _normalize_prefix(self, value: str) -> str:
        text = str(value or "").strip()
        if not text:
            return ""
        if not text.startswith("/"):
            text = f"/{text}"
        return text.rstrip("/")

    def _resolve_bound_port(self, site: web.TCPSite) -> int:
        server = getattr(site, "_server", None)
        if server is None:
            return self._config.port
        sockets = getattr(server, "sockets", None) or []
        if not sockets:
            return self._config.port
        return int(sockets[0].getsockname()[1])
