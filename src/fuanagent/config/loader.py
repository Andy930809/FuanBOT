"""Load application configuration from JSON and environment."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Optional

from .schema import AppConfig


def get_default_config_path() -> Path:
    return Path.home() / ".fuanagent" / "config.json"


def load_config(path: Optional[Path | str] = None) -> AppConfig:
    config_path = Path(path) if path else get_default_config_path()
    base_config = AppConfig()

    if not config_path.exists():
        return base_config

    data = _read_json(config_path)
    override = AppConfig.model_validate(data)
    merged = base_config.model_dump()
    merged.update(override.model_dump(exclude_unset=True))
    return AppConfig.model_validate(merged)


def build_default_config_payload() -> dict[str, Any]:
    payload = _normalize_paths(AppConfig().model_dump(by_alias=True, mode="python", exclude_none=False))
    payload["providers"]["openai"]["apiKey"] = payload["providers"]["openai"]["apiKey"] or ""
    payload["providers"]["openai"]["apiBase"] = payload["providers"]["openai"]["apiBase"] or ""
    payload["channels"]["discord"]["token"] = payload["channels"]["discord"]["token"] or ""
    payload["tools"]["web"]["apiKey"] = payload["tools"]["web"]["apiKey"] or ""
    payload["tools"]["web"]["searchEndpoint"] = payload["tools"]["web"]["searchEndpoint"] or ""
    payload["control_plane"]["token"] = payload["control_plane"]["token"] or ""
    return payload


def _read_json(path: Path) -> Mapping[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}

    if not raw.strip():
        return {}

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in config file: {path}") from exc


def _normalize_paths(value: Any) -> Any:
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, list):
        return [_normalize_paths(item) for item in value]
    if isinstance(value, dict):
        return {key: _normalize_paths(item) for key, item in value.items()}
    return value
