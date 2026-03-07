from __future__ import annotations

from pathlib import Path

from fuanagent.config.schema import AppConfig
from fuanagent.runtime import build_agent_loop, build_gateway_runtime


def _make_config(tmp_path: Path) -> AppConfig:
    return AppConfig.model_validate(
        {
            "agents": {
                "defaults": {
                    "workspace": str(tmp_path / "workspace"),
                    "model": "gpt-5.2",
                    "max_iterations": 7,
                    "max_tokens": 2048,
                    "temperature": 0.2,
                }
            },
            "providers": {
                "openai": {
                    "apiKey": "key",
                    "apiBase": "https://example.test/v1",
                }
            },
            "tools": {
                "web": {
                    "enabled": True,
                    "searchEndpoint": "https://search.test",
                    "apiKey": "web-key",
                    "timeoutSeconds": 9,
                    "userAgent": "TestAgent/1.0",
                },
                "exec": {
                    "auditEnabled": False,
                    "auditPath": str(tmp_path / "audit.jsonl"),
                    "timeoutSeconds": 42,
                    "playwrightCommandPolicy": "block",
                    "captureFullOutput": False,
                    "outputLogDir": "logs/custom_exec",
                    "resultMaxChars": 1234,
                    "waitStatusIntervalSeconds": 3,
                    "codexEvidenceRequired": False,
                },
            },
            "cron": {
                "enabled": True,
                "tasks": [
                    {
                        "name": "daily",
                        "schedule": "*/5 * * * *",
                        "prompt": "status report",
                        "session_key": "cron:daily",
                    }
                ],
            },
            "heartbeat": {
                "enabled": True,
                "interval_seconds": 12,
            },
            "control_plane": {
                "enabled": True,
                "host": "127.0.0.1",
                "port": 9001,
                "path": "/ws",
                "token": "token-1",
            },
            "web_console": {
                "enabled": True,
                "host": "127.0.0.1",
                "port": 9002,
                "path_prefix": "/console",
            },
            "storage": {
                "backend": "sqlite",
                "sqlite": {
                    "path": str(tmp_path / "data" / "bot.db"),
                    "journal_mode": "DELETE",
                    "synchronous": "FULL",
                }
            },
        }
    )


def test_build_agent_loop_uses_shared_runtime_config(tmp_path: Path):
    app_config = _make_config(tmp_path)

    loop = build_agent_loop(app_config, trace_enabled=True)

    assert loop.workspace == (tmp_path / "workspace").resolve()
    assert loop.model == "gpt-5.2"
    assert loop.max_iterations == 7
    assert loop.max_tokens == 2048
    assert loop.temperature == 0.2
    assert loop.trace.enabled is True
    assert loop.web_enabled is True
    assert loop.web_search_endpoint == "https://search.test"
    assert loop.web_api_key == "web-key"
    assert loop.web_timeout_seconds == 9
    assert loop.web_user_agent == "TestAgent/1.0"
    assert loop.exec_audit_enabled is False
    assert loop.exec_audit_path == str(tmp_path / "audit.jsonl")
    assert loop.exec_timeout_seconds == 42
    assert loop.playwright_command_policy == "block"
    assert loop.exec_capture_full_output is False
    assert loop.exec_output_log_dir == "logs/custom_exec"
    assert loop.exec_result_max_chars == 1234
    assert loop.exec_wait_status_interval_seconds == 3
    assert loop.exec_codex_evidence_required is False
    assert loop.storage_backend == "sqlite"
    assert loop.sqlite_store is not None
    assert loop.sqlite_store.path == tmp_path / "data" / "bot.db"
    assert loop.storage_sqlite_journal_mode == "DELETE"
    assert loop.storage_sqlite_synchronous == "FULL"


def test_build_gateway_runtime_builds_services_from_shared_factory(tmp_path: Path):
    app_config = _make_config(tmp_path)

    runtime = build_gateway_runtime(app_config, trace_enabled=True)

    assert runtime.agent_loop.model == "gpt-5.2"
    assert runtime.agent_loop.web_enabled is True
    assert runtime.agent_loop.storage_backend == "sqlite"
    assert runtime.cron_service is not None
    assert runtime.heartbeat_service._config.enabled is True
    assert runtime.heartbeat_service._config.interval_seconds == 12
    assert runtime.control_plane_service._config.port == 9001
    assert runtime.web_console_service._config.port == 9002
    assert runtime.manager.channel_names() == []
