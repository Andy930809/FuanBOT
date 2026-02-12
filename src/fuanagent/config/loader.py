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
