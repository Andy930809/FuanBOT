"""CLI commands."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Optional

import typer

from fuanagent.bus import MessageBus
from fuanagent.channels import ChannelManager
from fuanagent.config import get_default_config_path, load_config
from fuanagent.doctor import report_to_json, run_doctor
from fuanagent.runtime import build_agent_loop, build_gateway_runtime
from fuanagent.storage import SQLiteStore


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
                "timeoutSeconds": 60,
                "playwrightCommandPolicy": "warn",
                "captureFullOutput": True,
                "outputLogDir": "logs/exec_output",
                "resultMaxChars": 4000,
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
            "backend": "sqlite",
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
    agent_loop = build_agent_loop(app_config, trace_enabled=trace)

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
    runtime = build_gateway_runtime(app_config, trace_enabled=trace)

    async def _run() -> None:
        await runtime.manager.start()
        if runtime.cron_service:
            await runtime.cron_service.start()
        await runtime.heartbeat_service.start()
        await runtime.control_plane_service.start()
        await runtime.web_console_service.start()
        agent_task = asyncio.create_task(runtime.agent_loop.run(runtime.bus))
        try:
            await agent_task
        except asyncio.CancelledError:
            pass
        finally:
            await runtime.web_console_service.stop()
            await runtime.control_plane_service.stop()
            if runtime.cron_service:
                await runtime.cron_service.stop()
            await runtime.heartbeat_service.stop()
            await runtime.manager.stop()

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
def _create_sqlite_store_from_config(app_config) -> SQLiteStore | None:
    backend = str(app_config.storage.backend or "sqlite").strip().lower()
    if backend != "sqlite":
        typer.echo("storage.backend is not sqlite. jsonl is compatibility-only, query/export require sqlite.")
        return None
    return SQLiteStore(
        Path(app_config.storage.sqlite.path),
        journal_mode=app_config.storage.sqlite.journal_mode,
        synchronous=app_config.storage.sqlite.synchronous,
    )
