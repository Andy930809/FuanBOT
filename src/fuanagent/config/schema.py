"""Configuration schema definitions."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentDefaults(BaseModel):
    workspace: Path = Field(default=Path("~/.fuanagent/workspace"))
    model: str = "glm-4.5"
    max_iterations: int = 20
    max_tokens: int = 4096
    temperature: float = 0.7

    model_config = {
        "extra": "ignore",
        "arbitrary_types_allowed": True,
    }


class AgentsConfig(BaseModel):
    defaults: AgentDefaults = Field(default_factory=AgentDefaults)

    model_config = {"extra": "ignore"}


class ProviderConfig(BaseModel):
    api_key: Optional[str] = Field(default=None, alias="apiKey")
    api_base: Optional[str] = Field(default=None, alias="apiBase")

    model_config = {
        "extra": "ignore",
        "populate_by_name": True,
    }


class ProvidersConfig(BaseModel):
    openai: ProviderConfig = Field(default_factory=ProviderConfig)

    model_config = {
        "extra": "ignore",
        "populate_by_name": True,
    }


class DiscordConfig(BaseModel):
    enabled: bool = False
    token: Optional[str] = None
    prefix: str = "!"
    mention_only: bool = Field(default=True, alias="mentionOnly")
    allow_from: list[str] = Field(default_factory=list, alias="allowFrom")
    allow_guilds: list[str] = Field(default_factory=list, alias="allowGuilds")
    allow_channels: list[str] = Field(default_factory=list, alias="allowChannels")
    admins: list[str] = Field(default_factory=list)
    sync_commands: bool = False

    model_config = {
        "extra": "ignore",
        "populate_by_name": True,
    }


class ChannelsConfig(BaseModel):
    discord: DiscordConfig = Field(default_factory=DiscordConfig)

    model_config = {"extra": "ignore"}


class WebToolsConfig(BaseModel):
    enabled: bool = False
    search_endpoint: Optional[str] = Field(default=None, alias="searchEndpoint")
    api_key: Optional[str] = Field(default=None, alias="apiKey")
    timeout_seconds: int = Field(default=15, alias="timeoutSeconds")
    user_agent: str = Field(default="FuanAgent/0.1", alias="userAgent")

    model_config = {
        "extra": "ignore",
        "populate_by_name": True,
    }


class ExecToolsConfig(BaseModel):
    audit_enabled: bool = Field(default=True, alias="auditEnabled")
    audit_path: Optional[str] = Field(default=None, alias="auditPath")
    timeout_seconds: int = Field(default=60, alias="timeoutSeconds")
    playwright_command_policy: str = Field(default="warn", alias="playwrightCommandPolicy")
    capture_full_output: bool = Field(default=True, alias="captureFullOutput")
    output_log_dir: str = Field(default="logs/exec_output", alias="outputLogDir")
    result_max_chars: int = Field(default=4000, alias="resultMaxChars")
    wait_status_interval_seconds: int = Field(default=15, alias="waitStatusIntervalSeconds")
    codex_evidence_required: bool = Field(default=True, alias="codexEvidenceRequired")

    model_config = {
        "extra": "ignore",
        "populate_by_name": True,
    }


class ToolsConfig(BaseModel):
    web: WebToolsConfig = Field(default_factory=WebToolsConfig)
    exec: ExecToolsConfig = Field(default_factory=ExecToolsConfig)

    model_config = {
        "extra": "ignore",
        "populate_by_name": True,
    }


class CronTaskConfig(BaseModel):
    name: str
    schedule: str
    prompt: str
    session_key: str = "cron:default"
    enabled: bool = True

    model_config = {"extra": "ignore"}


class CronConfig(BaseModel):
    enabled: bool = False
    tasks: list[CronTaskConfig] = Field(default_factory=list)

    model_config = {"extra": "ignore"}


class HeartbeatConfig(BaseModel):
    enabled: bool = False
    interval_seconds: int = 60

    model_config = {"extra": "ignore"}


class ControlPlaneConfig(BaseModel):
    enabled: bool = False
    host: str = "127.0.0.1"
    port: int = 8765
    path: str = "/ws"
    token: Optional[str] = None

    model_config = {"extra": "ignore"}


class WebConsoleConfig(BaseModel):
    enabled: bool = False
    host: str = "127.0.0.1"
    port: int = 8780
    path_prefix: str = ""

    model_config = {"extra": "ignore"}


class StorageSQLiteConfig(BaseModel):
    path: str = "~/.fuanagent/data/fuanbot.db"
    journal_mode: str = "WAL"
    synchronous: str = "NORMAL"

    model_config = {"extra": "ignore"}


class StorageConfig(BaseModel):
    backend: str = "sqlite"
    sqlite: StorageSQLiteConfig = Field(default_factory=StorageSQLiteConfig)

    model_config = {"extra": "ignore"}


class AppConfig(BaseSettings):
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
    providers: ProvidersConfig = Field(default_factory=ProvidersConfig)
    channels: ChannelsConfig = Field(default_factory=ChannelsConfig)
    tools: ToolsConfig = Field(default_factory=ToolsConfig)
    cron: CronConfig = Field(default_factory=CronConfig)
    heartbeat: HeartbeatConfig = Field(default_factory=HeartbeatConfig)
    control_plane: ControlPlaneConfig = Field(default_factory=ControlPlaneConfig)
    web_console: WebConsoleConfig = Field(default_factory=WebConsoleConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)

    model_config = SettingsConfigDict(
        env_prefix="FUANAGENT_",
        env_nested_delimiter="__",
        extra="ignore",
        populate_by_name=True,
    )
