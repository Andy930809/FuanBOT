"""CLI commands."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Optional

import typer

from fuanagent.agent.loop import AgentLoop
from fuanagent.bus import MessageBus
from fuanagent.channels import ChannelManager
from fuanagent.channels.discord import DiscordChannel
from fuanagent.config import get_default_config_path, load_config
from fuanagent.control_plane import ControlPlaneService
from fuanagent.cron import CronService, CronTask
from fuanagent.doctor import report_to_json, run_doctor
from fuanagent.heartbeat import HeartbeatConfig, HeartbeatService
from fuanagent.providers import LiteLLMProvider
from fuanagent.storage import SQLiteStore
from fuanagent.web_console import WebConsoleService


app = typer.Typer(add_completion=False, no_args_is_help=True)


@app.command()
def onboard() -> None:
    """Create a starter config file."""
    config_path = get_default_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)

    if config_path.exists():
        typer.echo(f"Config already exists: {config_path}")
        return

    payload = {
        "agents": {
            "defaults": {
                "workspace": str(Path("~/.fuanagent/workspace")),
                "model": "glm-4.5",
                "max_iterations": 20,
                "max_tokens": 4096,
                "temperature": 0.7,
            }
        },
        "providers": {
            "openai": {
                "apiKey": "",
                "apiBase": "",
            }
        },
        "channels": {
            "discord": {
                "enabled": False,
                "token": "",
                "prefix": "!",
                "mentionOnly": True,
                "allowGuilds": [],
                "allowChannels": [],
                "allowFrom": [],
                "admins": [],
                "sync_commands": False
            }
        },
        "tools": {
            "web": {
                "enabled": False,
                "searchEndpoint": "",
                "apiKey": "",
                "timeoutSeconds": 15,
                "userAgent": "FuanAgent/0.1"
            },
            "exec": {
                "auditEnabled": True,
                "auditPath": None,
                "playwrightCommandPolicy": "warn",
                "captureFullOutput": True,
                "outputLogDir": "logs/exec_output",
                "waitStatusIntervalSeconds": 15,
                "codexEvidenceRequired": True
            }
        },
        "cron": {
            "enabled": False,
            "tasks": []
        },
        "heartbeat": {
            "enabled": False,
            "interval_seconds": 60
        },
        "control_plane": {
            "enabled": False,
            "host": "127.0.0.1",
            "port": 8765,
            "path": "/ws",
            "token": ""
        },
        "web_console": {
            "enabled": False,
            "host": "127.0.0.1",
            "port": 8780,
            "path_prefix": ""
        },
        "storage": {
            "backend": "jsonl",
            "sqlite": {
                "path": "~/.fuanagent/data/fuanbot.db",
                "journal_mode": "WAL",
                "synchronous": "NORMAL"
            }
        }
    }

    config_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    typer.echo(f"Created config at: {config_path}")


@app.command()
def agent(
    message: Optional[str] = typer.Option(None, "-m", "--message"),
    config: Optional[Path] = typer.Option(None, "--config"),
    trace: bool = typer.Option(False, "--trace"),
) -> None:
    """Chat with the agent in single-shot or interactive mode."""
    _load_dotenv()

    app_config = load_config(config)
    defaults = app_config.agents.defaults

    workspace = defaults.workspace.expanduser()
    workspace.mkdir(parents=True, exist_ok=True)

    provider = LiteLLMProvider(
        api_key=app_config.providers.openai.api_key,
        api_base=app_config.providers.openai.api_base,
        default_model=defaults.model,
    )

    agent_loop = AgentLoop(
        provider=provider,
        workspace=workspace,
        model=defaults.model,
        max_iterations=defaults.max_iterations,
        max_tokens=defaults.max_tokens,
        temperature=defaults.temperature,
        trace_enabled=trace,
        web_enabled=app_config.tools.web.enabled,
        web_search_endpoint=app_config.tools.web.search_endpoint,
        web_api_key=app_config.tools.web.api_key,
        web_timeout_seconds=app_config.tools.web.timeout_seconds,
        web_user_agent=app_config.tools.web.user_agent,
        exec_audit_enabled=app_config.tools.exec.audit_enabled,
        exec_audit_path=app_config.tools.exec.audit_path,
        playwright_command_policy=app_config.tools.exec.playwright_command_policy,
        exec_capture_full_output=app_config.tools.exec.capture_full_output,
        exec_output_log_dir=app_config.tools.exec.output_log_dir,
        exec_wait_status_interval_seconds=app_config.tools.exec.wait_status_interval_seconds,
        exec_codex_evidence_required=app_config.tools.exec.codex_evidence_required,
        storage_backend=app_config.storage.backend,
        storage_sqlite_path=app_config.storage.sqlite.path,
        storage_sqlite_journal_mode=app_config.storage.sqlite.journal_mode,
        storage_sqlite_synchronous=app_config.storage.sqlite.synchronous,
    )

    if message:
        response = asyncio.run(agent_loop.process_direct(message, session_key="cli:direct"))
        typer.echo(response)
        return

    typer.echo("FuanAgent ready. Type 'exit' to quit.")
    while True:
        user_input = typer.prompt("You")
        if user_input.strip().lower() in {"exit", "quit"}:
            break
        response = asyncio.run(agent_loop.process_direct(user_input, session_key="cli:interactive"))
        typer.echo(response)


@app.command()
def gateway(
    config: Optional[Path] = typer.Option(None, "--config"),
    trace: bool = typer.Option(False, "--trace"),
) -> None:
    """Start the gateway (MessageBus + channels)."""
    _load_dotenv()
    logging.basicConfig(level=logging.INFO)
    app_config = load_config(config)
    defaults = app_config.agents.defaults

    workspace = defaults.workspace.expanduser()
    workspace.mkdir(parents=True, exist_ok=True)

    provider = LiteLLMProvider(
        api_key=app_config.providers.openai.api_key,
        api_base=app_config.providers.openai.api_base,
        default_model=defaults.model,
    )

    agent_loop = AgentLoop(
        provider=provider,
        workspace=workspace,
        model=defaults.model,
        max_iterations=defaults.max_iterations,
        max_tokens=defaults.max_tokens,
        temperature=defaults.temperature,
        trace_enabled=trace,
        web_enabled=app_config.tools.web.enabled,
        web_search_endpoint=app_config.tools.web.search_endpoint,
        web_api_key=app_config.tools.web.api_key,
        web_timeout_seconds=app_config.tools.web.timeout_seconds,
        web_user_agent=app_config.tools.web.user_agent,
        exec_audit_enabled=app_config.tools.exec.audit_enabled,
        exec_audit_path=app_config.tools.exec.audit_path,
        playwright_command_policy=app_config.tools.exec.playwright_command_policy,
        exec_capture_full_output=app_config.tools.exec.capture_full_output,
        exec_output_log_dir=app_config.tools.exec.output_log_dir,
        exec_wait_status_interval_seconds=app_config.tools.exec.wait_status_interval_seconds,
        exec_codex_evidence_required=app_config.tools.exec.codex_evidence_required,
        storage_backend=app_config.storage.backend,
        storage_sqlite_path=app_config.storage.sqlite.path,
        storage_sqlite_journal_mode=app_config.storage.sqlite.journal_mode,
        storage_sqlite_synchronous=app_config.storage.sqlite.synchronous,
    )

    bus = MessageBus()
    manager = ChannelManager(bus)

    cron_service = None
    if app_config.cron.enabled:
        cron_tasks = [
            CronTask(
                name=task.name,
                schedule=task.schedule,
                prompt=task.prompt,
                session_key=task.session_key,
                enabled=task.enabled,
            )
            for task in app_config.cron.tasks
        ]
        cron_service = CronService(agent_loop, cron_tasks)

    heartbeat_service = HeartbeatService(
        bus,
        agent_loop.subagents,
        HeartbeatConfig(
            enabled=app_config.heartbeat.enabled,
            interval_seconds=app_config.heartbeat.interval_seconds,
        ),
    )
    control_plane_service = ControlPlaneService(
        bus,
        app_config.control_plane,
        status_provider=lambda: _build_runtime_status(manager, bus),
    )
    web_console_service = WebConsoleService(
        bus,
        app_config.web_console,
        status_provider=lambda: _build_runtime_status(manager, bus),
    )

    if app_config.channels.discord.enabled:
        manager.register(DiscordChannel(app_config.channels.discord, bus))

    async def _run() -> None:
        await manager.start()
        if cron_service:
            await cron_service.start()
        await heartbeat_service.start()
        await control_plane_service.start()
        await web_console_service.start()
        agent_task = asyncio.create_task(agent_loop.run(bus))
        try:
            await agent_task
        except asyncio.CancelledError:
            pass
        finally:
            await web_console_service.stop()
            await control_plane_service.stop()
            if cron_service:
                await cron_service.stop()
            await heartbeat_service.stop()
            await manager.stop()

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        typer.echo("Gateway stopped")


@app.command()
def doctor(
    config: Optional[Path] = typer.Option(None, "--config"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Run diagnostics for config and runtime prerequisites."""
    _load_dotenv()
    config_path = Path(config) if config else get_default_config_path()
    app_config = load_config(config)
    report = run_doctor(app_config, config_path=config_path)

    if as_json:
        typer.echo(report_to_json(report))
    else:
        typer.echo(report.to_text())

    if report.fail_count > 0:
        raise typer.Exit(code=1)


@app.command("storage-query")
def storage_query(
    kind: str = typer.Option("sessions", "--kind"),
    session_key: Optional[str] = typer.Option(None, "--session-key"),
    keyword: Optional[str] = typer.Option(None, "--keyword"),
    memory_type: Optional[str] = typer.Option(None, "--memory-type"),
    limit: int = typer.Option(50, "--limit"),
    config: Optional[Path] = typer.Option(None, "--config"),
) -> None:
    """Query SQLite storage records."""
    _load_dotenv()
    app_config = load_config(config)
    store = _create_sqlite_store_from_config(app_config)
    if store is None:
        raise typer.Exit(code=1)

    kind_key = kind.strip().lower()
    if kind_key == "sessions":
        rows = store.query_sessions(session_key=session_key, keyword=keyword, limit=limit)
    elif kind_key == "memory":
        rows = store.query_memory(
            memory_type=memory_type,
            keyword=keyword,
            limit=limit,
        )
    elif kind_key in {"audit", "audits", "exec"}:
        rows = store.query_exec_audits(session_key=session_key, keyword=keyword, limit=limit)
    else:
        typer.echo("Unsupported kind. Use sessions|memory|audit.")
        raise typer.Exit(code=1)

    typer.echo(json.dumps({"kind": kind_key, "count": len(rows), "rows": rows}, ensure_ascii=True, indent=2))


@app.command("storage-export")
def storage_export(
    output: Path = typer.Option(..., "--output"),
    limit: int = typer.Option(200, "--limit"),
    config: Optional[Path] = typer.Option(None, "--config"),
) -> None:
    """Export SQLite storage snapshot to JSON file."""
    _load_dotenv()
    app_config = load_config(config)
    store = _create_sqlite_store_from_config(app_config)
    if store is None:
        raise typer.Exit(code=1)

    snapshot = store.export_snapshot(limit=limit)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(snapshot, ensure_ascii=True, indent=2), encoding="utf-8")
    typer.echo(f"Exported snapshot to: {output}")


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:
        pass


def _build_runtime_status(manager: ChannelManager, bus: MessageBus) -> dict[str, object]:
    discord_connected: bool | None = None
    discord_channel = manager.get_channel("discord")
    if discord_channel is not None and hasattr(discord_channel, "bot"):
        bot = getattr(discord_channel, "bot")
        if bot is None:
            discord_connected = False
        else:
            is_closed = getattr(bot, "is_closed", None)
            if callable(is_closed):
                discord_connected = not bool(is_closed())
            else:
                discord_connected = True
    return {
        "channels": manager.channel_names(),
        "discord_connected": discord_connected,
        "inbound_queue": bus.inbound.qsize(),
        "outbound_queue": bus.outbound.qsize(),
    }


def _create_sqlite_store_from_config(app_config) -> SQLiteStore | None:
    backend = str(app_config.storage.backend or "jsonl").strip().lower()
    if backend != "sqlite":
        typer.echo("storage.backend is not sqlite.")
        return None
    return SQLiteStore(
        Path(app_config.storage.sqlite.path),
        journal_mode=app_config.storage.sqlite.journal_mode,
        synchronous=app_config.storage.sqlite.synchronous,
    )
