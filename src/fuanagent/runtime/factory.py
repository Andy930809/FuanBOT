"""Runtime factory for agent and gateway commands."""

from __future__ import annotations

from dataclasses import dataclass

from fuanagent.agent.loop import AgentLoop
from fuanagent.bus import MessageBus
from fuanagent.channels import ChannelManager
from fuanagent.channels.discord import DiscordChannel
from fuanagent.config.schema import AppConfig
from fuanagent.control_plane import ControlPlaneService
from fuanagent.cron import CronService, CronTask
from fuanagent.heartbeat import HeartbeatConfig, HeartbeatService
from fuanagent.providers import LiteLLMProvider
from fuanagent.web_console import WebConsoleService


@dataclass
class GatewayRuntime:
    agent_loop: AgentLoop
    bus: MessageBus
    manager: ChannelManager
    cron_service: CronService | None
    heartbeat_service: HeartbeatService
    control_plane_service: ControlPlaneService
    web_console_service: WebConsoleService


def build_agent_loop(app_config: AppConfig, *, trace_enabled: bool = False) -> AgentLoop:
    defaults = app_config.agents.defaults
    workspace = defaults.workspace.expanduser()
    workspace.mkdir(parents=True, exist_ok=True)

    provider = LiteLLMProvider(
        api_key=app_config.providers.openai.api_key,
        api_base=app_config.providers.openai.api_base,
        default_model=defaults.model,
    )
    return AgentLoop(
        provider=provider,
        workspace=workspace,
        model=defaults.model,
        max_iterations=defaults.max_iterations,
        max_tokens=defaults.max_tokens,
        temperature=defaults.temperature,
        trace_enabled=trace_enabled,
        web_enabled=app_config.tools.web.enabled,
        web_search_endpoint=app_config.tools.web.search_endpoint,
        web_api_key=app_config.tools.web.api_key,
        web_timeout_seconds=app_config.tools.web.timeout_seconds,
        web_user_agent=app_config.tools.web.user_agent,
        exec_audit_enabled=app_config.tools.exec.audit_enabled,
        exec_audit_path=app_config.tools.exec.audit_path,
        exec_timeout_seconds=app_config.tools.exec.timeout_seconds,
        playwright_command_policy=app_config.tools.exec.playwright_command_policy,
        exec_capture_full_output=app_config.tools.exec.capture_full_output,
        exec_output_log_dir=app_config.tools.exec.output_log_dir,
        exec_result_max_chars=app_config.tools.exec.result_max_chars,
        exec_wait_status_interval_seconds=app_config.tools.exec.wait_status_interval_seconds,
        exec_codex_evidence_required=app_config.tools.exec.codex_evidence_required,
        storage_backend=app_config.storage.backend,
        storage_sqlite_path=app_config.storage.sqlite.path,
        storage_sqlite_journal_mode=app_config.storage.sqlite.journal_mode,
        storage_sqlite_synchronous=app_config.storage.sqlite.synchronous,
    )


def build_gateway_runtime(
    app_config: AppConfig,
    *,
    trace_enabled: bool = False,
) -> GatewayRuntime:
    agent_loop = build_agent_loop(app_config, trace_enabled=trace_enabled)
    bus = MessageBus()
    manager = ChannelManager(bus)

    if app_config.channels.discord.enabled:
        manager.register(DiscordChannel(app_config.channels.discord, bus))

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
    return GatewayRuntime(
        agent_loop=agent_loop,
        bus=bus,
        manager=manager,
        cron_service=cron_service,
        heartbeat_service=heartbeat_service,
        control_plane_service=control_plane_service,
        web_console_service=web_console_service,
    )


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
