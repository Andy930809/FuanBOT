from __future__ import annotations

from pathlib import Path

from fuanagent.config.schema import AppConfig
from fuanagent.doctor import run_doctor


def test_run_doctor_reports_missing_required_fields(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("fuanagent.doctor.shutil.which", lambda _name: None)
    config = AppConfig.model_validate(
        {
            "agents": {"defaults": {"workspace": str(tmp_path / "workspace"), "model": ""}},
            "providers": {"openai": {"apiKey": "", "apiBase": ""}},
            "channels": {"discord": {"enabled": True, "token": ""}},
            "tools": {"web": {"enabled": True, "searchEndpoint": ""}},
            "control_plane": {"enabled": True, "token": ""},
            "web_console": {"enabled": True, "port": 90000},
            "storage": {
                "backend": "sqlite",
                "sqlite": {"path": str(tmp_path / "fuanbot.db")},
            },
        }
    )

    report = run_doctor(config, config_path=tmp_path / "missing.json")
    checks = {item.id: item for item in report.checks}

    assert checks["agents.model"].status == "fail"
    assert checks["providers.openai.api_key"].status == "fail"
    assert checks["providers.openai.api_base"].status == "fail"
    assert checks["channels.discord.token"].status == "fail"
    assert checks["tools.web.search_endpoint"].status == "fail"
    assert checks["web_console.port"].status == "fail"
    assert report.fail_count >= 6


def test_run_doctor_passes_core_checks(monkeypatch, tmp_path: Path):
    def fake_which(name: str):
        if name in {"codex", "playwright-cli"}:
            return f"/fake/{name}"
        return None

    monkeypatch.setattr("fuanagent.doctor.shutil.which", fake_which)

    config_path = tmp_path / "config.json"
    config_path.write_text("{}", encoding="utf-8")
    workspace = tmp_path / "workspace"
    config = AppConfig.model_validate(
        {
            "agents": {"defaults": {"workspace": str(workspace), "model": "glm-4.5"}},
            "providers": {"openai": {"apiKey": "k", "apiBase": "https://example.test"}},
            "channels": {
                "discord": {
                    "enabled": True,
                    "token": "token",
                    "allowGuilds": ["g1"],
                }
            },
            "tools": {
                "web": {
                    "enabled": True,
                    "searchEndpoint": "https://example.test/search",
                    "apiKey": "web-key",
                }
            },
            "control_plane": {"enabled": True, "token": "cp-token"},
            "web_console": {"enabled": True, "port": 8780},
            "storage": {
                "backend": "sqlite",
                "sqlite": {"path": str(tmp_path / "fuanbot.db")},
            },
        }
    )

    report = run_doctor(config, config_path=config_path)
    checks = {item.id: item for item in report.checks}

    assert checks["agents.workspace"].status == "pass"
    assert checks["providers.openai.api_key"].status == "pass"
    assert checks["channels.discord.token"].status == "pass"
    assert checks["tools.web.search_endpoint"].status == "pass"
    assert checks["control_plane.token"].status == "pass"
    assert checks["web_console.port"].status == "pass"
    assert checks["storage.backend"].status == "pass"
    assert checks["storage.sqlite.path"].status == "pass"
    assert checks["runtime.codex"].status == "pass"
    assert checks["runtime.playwright_cli"].status == "pass"
    assert report.fail_count == 0


def test_run_doctor_warns_for_jsonl_backend(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("fuanagent.doctor.shutil.which", lambda _name: None)
    config = AppConfig.model_validate(
        {
            "agents": {"defaults": {"workspace": str(tmp_path / "workspace"), "model": "glm-4.5"}},
            "providers": {"openai": {"apiKey": "k", "apiBase": "https://example.test"}},
            "storage": {"backend": "jsonl"},
        }
    )

    report = run_doctor(config, config_path=tmp_path / "config.json")
    checks = {item.id: item for item in report.checks}

    assert checks["storage.backend"].status == "warn"
    assert "compatibility-only" in checks["storage.backend"].summary


def test_run_doctor_fails_for_unusable_sqlite_path(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("fuanagent.doctor.shutil.which", lambda _name: None)
    blocked_parent = tmp_path / "blocked"
    blocked_parent.write_text("occupied", encoding="utf-8")
    config = AppConfig.model_validate(
        {
            "agents": {"defaults": {"workspace": str(tmp_path / "workspace"), "model": "glm-4.5"}},
            "providers": {"openai": {"apiKey": "k", "apiBase": "https://example.test"}},
            "storage": {
                "backend": "sqlite",
                "sqlite": {"path": str(blocked_parent / "fuanbot.db")},
            },
        }
    )

    report = run_doctor(config, config_path=tmp_path / "config.json")
    checks = {item.id: item for item in report.checks}

    assert checks["storage.backend"].status == "pass"
    assert checks["storage.sqlite.path"].status == "fail"


def test_run_doctor_fails_for_remote_control_plane_without_token(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("fuanagent.doctor.shutil.which", lambda _name: None)
    config = AppConfig.model_validate(
        {
            "agents": {"defaults": {"workspace": str(tmp_path / "workspace"), "model": "glm-4.5"}},
            "providers": {"openai": {"apiKey": "k", "apiBase": "https://example.test"}},
            "control_plane": {
                "enabled": True,
                "host": "0.0.0.0",
                "port": 8765,
                "path": "/ws",
                "token": "",
            },
            "storage": {
                "backend": "sqlite",
                "sqlite": {"path": str(tmp_path / "fuanbot.db")},
            },
        }
    )

    report = run_doctor(config, config_path=tmp_path / "config.json")
    checks = {item.id: item for item in report.checks}

    assert checks["control_plane.host"].status == "fail"
    assert checks["control_plane.token"].status == "fail"


def test_run_doctor_fails_for_remote_web_console(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("fuanagent.doctor.shutil.which", lambda _name: None)
    config = AppConfig.model_validate(
        {
            "agents": {"defaults": {"workspace": str(tmp_path / "workspace"), "model": "glm-4.5"}},
            "providers": {"openai": {"apiKey": "k", "apiBase": "https://example.test"}},
            "web_console": {
                "enabled": True,
                "host": "0.0.0.0",
                "port": 8780,
            },
            "storage": {
                "backend": "sqlite",
                "sqlite": {"path": str(tmp_path / "fuanbot.db")},
            },
        }
    )

    report = run_doctor(config, config_path=tmp_path / "config.json")
    checks = {item.id: item for item in report.checks}

    assert checks["web_console.host"].status == "fail"
