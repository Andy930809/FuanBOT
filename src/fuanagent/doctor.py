"""Runtime doctor checks."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Literal, Optional

from fuanagent.access import is_loopback_host
from fuanagent.config.schema import AppConfig
from fuanagent.storage import SQLiteStore


CheckStatus = Literal["pass", "warn", "fail"]


@dataclass
class DoctorCheck:
    id: str
    status: CheckStatus
    summary: str
    fix: str = ""
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status,
            "summary": self.summary,
            "fix": self.fix,
            "details": self.details,
        }


@dataclass
class DoctorReport:
    checks: List[DoctorCheck]

    @property
    def fail_count(self) -> int:
        return sum(1 for item in self.checks if item.status == "fail")

    @property
    def warn_count(self) -> int:
        return sum(1 for item in self.checks if item.status == "warn")

    @property
    def pass_count(self) -> int:
        return sum(1 for item in self.checks if item.status == "pass")

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": {
                "pass": self.pass_count,
                "warn": self.warn_count,
                "fail": self.fail_count,
                "total": len(self.checks),
            },
            "checks": [item.to_dict() for item in self.checks],
        }

    def to_text(self) -> str:
        lines = [
            f"Doctor summary: pass={self.pass_count} warn={self.warn_count} fail={self.fail_count}"
        ]
        for item in self.checks:
            line = f"[{item.status.upper()}] {item.id} - {item.summary}"
            lines.append(line)
            if item.fix:
                lines.append(f"  fix: {item.fix}")
        return "\n".join(lines)


def run_doctor(
    config: AppConfig,
    *,
    config_path: Optional[Path] = None,
    workspace_root: Optional[Path] = None,
) -> DoctorReport:
    checks: list[DoctorCheck] = []
    workspace = workspace_root or config.agents.defaults.workspace.expanduser()
    checks.append(_check_config_path(config_path))
    checks.append(_check_workspace(workspace))
    checks.extend(_check_storage(config))
    checks.extend(_check_provider(config))
    checks.extend(_check_discord(config))
    checks.extend(_check_web_tools(config))
    checks.extend(_check_control_plane(config))
    checks.extend(_check_web_console(config))
    checks.extend(_check_commands())
    return DoctorReport(checks=checks)


def _check_config_path(config_path: Optional[Path]) -> DoctorCheck:
    if config_path is None:
        return DoctorCheck(
            id="config.path",
            status="warn",
            summary="Config path is not specified.",
            fix="Pass --config or create ~/.fuanagent/config.json.",
        )
    if config_path.exists():
        return DoctorCheck(
            id="config.path",
            status="pass",
            summary="Config file exists.",
            details={"path": str(config_path)},
        )
    return DoctorCheck(
        id="config.path",
        status="warn",
        summary="Config file not found, using defaults.",
        fix="Run `fuanagent onboard` to generate config.",
        details={"path": str(config_path)},
    )


def _check_workspace(workspace: Path) -> DoctorCheck:
    try:
        workspace.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        return DoctorCheck(
            id="agents.workspace",
            status="fail",
            summary="Workspace is not accessible.",
            fix="Set agents.defaults.workspace to a writable path.",
            details={"path": str(workspace), "error": str(exc)},
        )

    probe = workspace / ".doctor_write_probe"
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except Exception as exc:
        return DoctorCheck(
            id="agents.workspace",
            status="fail",
            summary="Workspace is not writable.",
            fix="Grant write permission to workspace.",
            details={"path": str(workspace), "error": str(exc)},
        )

    return DoctorCheck(
        id="agents.workspace",
        status="pass",
        summary="Workspace is writable.",
        details={"path": str(workspace)},
    )


def _check_storage(config: AppConfig) -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []
    backend = str(config.storage.backend or "").strip().lower()
    supported_backends = {"jsonl", "sqlite"}
    if backend not in supported_backends:
        checks.append(
            DoctorCheck(
                id="storage.backend",
                status="fail",
                summary="Storage backend is unsupported.",
                fix="Set storage.backend to sqlite. jsonl is compatibility-only.",
                details={"backend": backend},
            )
        )
        return checks

    if backend == "jsonl":
        checks.append(
            DoctorCheck(
                id="storage.backend",
                status="warn",
                summary="JSONL backend is compatibility-only.",
                fix="Switch storage.backend to sqlite for the default mainline path.",
                details={"backend": backend},
            )
        )
        return checks

    checks.append(
        DoctorCheck(
            id="storage.backend",
            status="pass",
            summary="SQLite backend is active.",
            details={"backend": backend},
        )
    )

    sqlite_path_raw = str(config.storage.sqlite.path or "").strip()
    if not sqlite_path_raw:
        checks.append(
            DoctorCheck(
                id="storage.sqlite.path",
                status="fail",
                summary="SQLite path is empty.",
                fix="Set storage.sqlite.path to a writable database path.",
            )
        )
        return checks

    db_path = Path(sqlite_path_raw).expanduser()
    existed_before = db_path.exists()
    try:
        SQLiteStore(
            db_path,
            journal_mode=config.storage.sqlite.journal_mode,
            synchronous=config.storage.sqlite.synchronous,
        )
    except Exception as exc:
        checks.append(
            DoctorCheck(
                id="storage.sqlite.path",
                status="fail",
                summary="SQLite path cannot be initialized.",
                fix="Set storage.sqlite.path to a writable location and verify parent directory permissions.",
                details={"path": str(db_path), "error": str(exc)},
            )
        )
        return checks

    checks.append(
        DoctorCheck(
            id="storage.sqlite.path",
            status="pass",
            summary="SQLite path can be initialized.",
            details={
                "path": str(db_path),
                "existed": existed_before,
                "journal_mode": config.storage.sqlite.journal_mode,
                "synchronous": config.storage.sqlite.synchronous,
            },
        )
    )
    return checks


def _check_provider(config: AppConfig) -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []
    model = str(config.agents.defaults.model or "").strip()
    if model:
        checks.append(
            DoctorCheck(
                id="agents.model",
                status="pass",
                summary="Model is configured.",
                details={"model": model},
            )
        )
    else:
        checks.append(
            DoctorCheck(
                id="agents.model",
                status="fail",
                summary="Model is missing.",
                fix="Set agents.defaults.model in config.",
            )
        )

    api_key = str(config.providers.openai.api_key or "").strip()
    api_base = str(config.providers.openai.api_base or "").strip()
    checks.append(
        DoctorCheck(
            id="providers.openai.api_key",
            status="pass" if api_key else "fail",
            summary="OpenAI API key is configured." if api_key else "OpenAI API key is missing.",
            fix="" if api_key else "Set providers.openai.apiKey.",
        )
    )
    checks.append(
        DoctorCheck(
            id="providers.openai.api_base",
            status="pass" if api_base else "fail",
            summary="OpenAI API base is configured." if api_base else "OpenAI API base is missing.",
            fix="" if api_base else "Set providers.openai.apiBase.",
        )
    )
    return checks


def _check_discord(config: AppConfig) -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []
    discord = config.channels.discord
    if not discord.enabled:
        checks.append(
            DoctorCheck(
                id="channels.discord.enabled",
                status="warn",
                summary="Discord channel is disabled.",
                fix="Set channels.discord.enabled=true if Discord is required.",
            )
        )
        return checks

    checks.append(
        DoctorCheck(
            id="channels.discord.enabled",
            status="pass",
            summary="Discord channel is enabled.",
        )
    )
    token = str(discord.token or "").strip()
    checks.append(
        DoctorCheck(
            id="channels.discord.token",
            status="pass" if token else "fail",
            summary="Discord token is configured." if token else "Discord token is missing.",
            fix="" if token else "Set channels.discord.token or DISCORD_BOT_TOKEN.",
        )
    )

    has_allowlist = bool(discord.allow_from or discord.allow_channels or discord.allow_guilds)
    checks.append(
        DoctorCheck(
            id="channels.discord.allowlist",
            status="pass" if has_allowlist else "warn",
            summary="Discord allowlist is configured."
            if has_allowlist
            else "Discord allowlist is empty.",
            fix=""
            if has_allowlist
            else "Set allowGuilds/allowChannels/allowFrom in production.",
        )
    )
    return checks


def _check_web_tools(config: AppConfig) -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []
    web_cfg = config.tools.web
    if not web_cfg.enabled:
        checks.append(
            DoctorCheck(
                id="tools.web.enabled",
                status="warn",
                summary="Web tools are disabled.",
                fix="Set tools.web.enabled=true to enable search/fetch.",
            )
        )
        return checks

    checks.append(
        DoctorCheck(
            id="tools.web.enabled",
            status="pass",
            summary="Web tools are enabled.",
        )
    )

    endpoint = str(web_cfg.search_endpoint or "").strip()
    checks.append(
        DoctorCheck(
            id="tools.web.search_endpoint",
            status="pass" if endpoint else "fail",
            summary="Web search endpoint is configured."
            if endpoint
            else "Web search endpoint is missing.",
            fix="" if endpoint else "Set tools.web.searchEndpoint.",
        )
    )
    api_key = str(web_cfg.api_key or "").strip()
    checks.append(
        DoctorCheck(
            id="tools.web.api_key",
            status="pass" if api_key else "warn",
            summary="Web API key is configured." if api_key else "Web API key is empty.",
            fix="" if api_key else "Set tools.web.apiKey if provider requires auth.",
        )
    )
    return checks


def _check_control_plane(config: AppConfig) -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []
    cp = config.control_plane
    if not cp.enabled:
        checks.append(
            DoctorCheck(
                id="control_plane.enabled",
                status="warn",
                summary="WS control plane is disabled.",
                fix="Set control_plane.enabled=true to expose WS API.",
            )
        )
        return checks

    checks.append(
        DoctorCheck(
            id="control_plane.enabled",
            status="pass",
            summary="WS control plane is enabled.",
        )
    )
    host = str(cp.host or "").strip()
    host_safe = is_loopback_host(host)
    token = str(cp.token or "").strip()
    checks.append(
        DoctorCheck(
            id="control_plane.host",
            status="pass" if host_safe or token else "fail",
            summary="Control plane host binding is safe."
            if host_safe or token
            else "Control plane is exposed on a non-loopback host without a token.",
            fix=""
            if host_safe or token
            else "Bind control_plane.host to 127.0.0.1 or set control_plane.token.",
            details={"host": host},
        )
    )
    checks.append(
        DoctorCheck(
            id="control_plane.token",
            status="pass" if token else ("pass" if host_safe else "fail"),
            summary="Control plane token is configured."
            if token
            else (
                "Control plane token is empty, but loopback-only binding is active."
                if host_safe
                else "Control plane token is empty."
            ),
            fix=""
            if token or host_safe
            else "Set control_plane.token in non-local environments.",
        )
    )
    return checks


def _check_web_console(config: AppConfig) -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []
    web_console = config.web_console
    if not web_console.enabled:
        checks.append(
            DoctorCheck(
                id="web_console.enabled",
                status="warn",
                summary="Web console is disabled.",
                fix="Set web_console.enabled=true to view runtime status.",
            )
        )
        return checks

    checks.append(
        DoctorCheck(
            id="web_console.enabled",
            status="pass",
            summary="Web console is enabled.",
        )
    )
    host = str(web_console.host or "").strip()
    checks.append(
        DoctorCheck(
            id="web_console.host",
            status="pass" if is_loopback_host(host) else "fail",
            summary="Web console host binding is loopback-only."
            if is_loopback_host(host)
            else "Web console is exposed on a non-loopback host.",
            fix="" if is_loopback_host(host) else "Bind web_console.host to 127.0.0.1.",
            details={"host": host},
        )
    )
    if 1 <= int(web_console.port) <= 65535:
        checks.append(
            DoctorCheck(
                id="web_console.port",
                status="pass",
                summary="Web console port is valid.",
                details={"port": web_console.port},
            )
        )
    else:
        checks.append(
            DoctorCheck(
                id="web_console.port",
                status="fail",
                summary="Web console port is invalid.",
                fix="Set web_console.port between 1 and 65535.",
                details={"port": web_console.port},
            )
        )
    return checks


def _check_commands() -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []
    codex_path = shutil.which("codex")
    playwright_path = shutil.which("playwright-cli")

    checks.append(
        DoctorCheck(
            id="runtime.codex",
            status="pass" if codex_path else "warn",
            summary="Codex CLI found." if codex_path else "Codex CLI not found.",
            fix="" if codex_path else "Install codex CLI or update PATH.",
            details={"path": codex_path or ""},
        )
    )
    checks.append(
        DoctorCheck(
            id="runtime.playwright_cli",
            status="pass" if playwright_path else "warn",
            summary="playwright-cli found."
            if playwright_path
            else "playwright-cli not found.",
            fix="" if playwright_path else "Install playwright-cli or update PATH.",
            details={"path": playwright_path or ""},
        )
    )
    return checks


def report_to_json(report: DoctorReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=True, indent=2)
