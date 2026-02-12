from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from fuanagent.cli.commands import app


def test_onboard_creates_config(monkeypatch, tmp_path: Path):
    def fake_home() -> Path:
        return tmp_path

    monkeypatch.setattr(Path, "home", fake_home)

    runner = CliRunner()
    result = runner.invoke(app, ["onboard"])

    assert result.exit_code == 0
    config_path = tmp_path / ".fuanagent" / "config.json"
    assert config_path.exists()
