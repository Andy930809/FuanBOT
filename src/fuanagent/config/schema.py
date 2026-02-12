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


class AppConfig(BaseSettings):
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
    providers: ProvidersConfig = Field(default_factory=ProvidersConfig)
    channels: ChannelsConfig = Field(default_factory=ChannelsConfig)
    cron: CronConfig = Field(default_factory=CronConfig)
    heartbeat: HeartbeatConfig = Field(default_factory=HeartbeatConfig)

    model_config = SettingsConfigDict(
        env_prefix="FUANAGENT_",
        env_nested_delimiter="__",
        extra="ignore",
        populate_by_name=True,
    )
