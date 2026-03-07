from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from fuanagent.cli.commands import app
from fuanagent.config.loader import build_default_config_payload


def test_onboard_creates_config(monkeypatch, tmp_path: Path):
    def fake_home() -> Path:
        return tmp_path

    monkeypatch.setattr(Path, "home", fake_home)

    runner = CliRunner()
    result = runner.invoke(app, ["onboard"])

    assert result.exit_code == 0
    config_path = tmp_path / ".fuanagent" / "config.json"
    assert config_path.exists()
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    assert payload["control_plane"]["enabled"] is False
    assert payload["control_plane"]["path"] == "/ws"
    assert payload["web_console"]["enabled"] is False
    assert payload["web_console"]["port"] == 8780
    assert payload["tools"]["exec"]["timeoutSeconds"] == 60
    assert payload["tools"]["exec"]["resultMaxChars"] == 4000
    assert payload["storage"]["backend"] == "sqlite"
    assert payload["storage"]["sqlite"]["path"] == "~/.fuanagent/data/fuanbot.db"
    assert payload == build_default_config_payload()


def test_doctor_json_output_success(tmp_path: Path):
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "agents": {"defaults": {"workspace": str(tmp_path / "workspace"), "model": "glm-4.5"}},
                "providers": {"openai": {"apiKey": "k", "apiBase": "https://example.test"}},
                "channels": {"discord": {"enabled": False}},
                "tools": {"web": {"enabled": False}},
                "control_plane": {"enabled": False},
                "web_console": {"enabled": False},
                "storage": {
                    "backend": "sqlite",
                    "sqlite": {"path": str(tmp_path / "fuanbot.db")},
                },
            }
        ),
        encoding="utf-8",
    )

    runner = CliRunner()
    result = runner.invoke(app, ["doctor", "--config", str(config_path), "--json"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["summary"]["fail"] == 0
    checks = {item["id"]: item for item in payload["checks"]}
    assert checks["storage.backend"]["status"] == "pass"
    assert checks["storage.sqlite.path"]["status"] == "pass"


def test_doctor_fails_when_required_provider_fields_missing(tmp_path: Path):
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "agents": {"defaults": {"workspace": str(tmp_path / "workspace"), "model": "glm-4.5"}},
                "providers": {"openai": {"apiKey": "", "apiBase": ""}},
                "storage": {
                    "backend": "sqlite",
                    "sqlite": {"path": str(tmp_path / "fuanbot.db")},
                },
            }
        ),
        encoding="utf-8",
    )

    runner = CliRunner()
    result = runner.invoke(app, ["doctor", "--config", str(config_path), "--json"])
    assert result.exit_code == 1
