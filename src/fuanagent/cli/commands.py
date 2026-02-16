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
from fuanagent.cron import CronService, CronTask
from fuanagent.heartbeat import HeartbeatConfig, HeartbeatService
from fuanagent.providers import LiteLLMProvider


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

    if app_config.channels.discord.enabled:
        manager.register(DiscordChannel(app_config.channels.discord, bus))

    async def _run() -> None:
        await manager.start()
        if cron_service:
            await cron_service.start()
        await heartbeat_service.start()
        agent_task = asyncio.create_task(agent_loop.run(bus))
        try:
            await agent_task
        except asyncio.CancelledError:
            pass
        finally:
            if cron_service:
                await cron_service.stop()
            await heartbeat_service.stop()
            await manager.stop()

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        typer.echo("Gateway stopped")


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:
        pass
