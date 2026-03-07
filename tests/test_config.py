from __future__ import annotations

import json

from fuanagent.config.loader import load_config


def test_load_config_from_file(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "agents": {"defaults": {"model": "glm-4.5"}},
                "providers": {"openai": {"apiKey": "test-key"}},
                "channels": {
                    "discord": {
                        "mentionOnly": False,
                        "allowGuilds": ["guild"],
                        "allowChannels": ["chan"],
                    }
                },
                "tools": {
                    "web": {
                        "enabled": True,
                        "searchEndpoint": "https://example.test/search",
                    },
                    "exec": {
                        "timeoutSeconds": 45,
                        "playwrightCommandPolicy": "block",
                        "captureFullOutput": False,
                        "outputLogDir": "runtime/exec_logs",
                        "resultMaxChars": 1200,
                        "waitStatusIntervalSeconds": 9,
                        "codexEvidenceRequired": False,
                    },
                },
                "storage": {
                    "backend": "sqlite",
                    "sqlite": {
                        "path": "runtime/fuanbot.db",
                        "journal_mode": "WAL",
                        "synchronous": "NORMAL",
                    },
                },
            }
        ),
        encoding="utf-8",
    )

    config = load_config(config_path)
    assert config.agents.defaults.model == "glm-4.5"
    assert config.providers.openai.api_key == "test-key"
    assert config.channels.discord.allow_guilds == ["guild"]
    assert config.channels.discord.allow_channels == ["chan"]
    assert config.channels.discord.mention_only is False
    assert config.tools.web.enabled is True
    assert config.tools.web.search_endpoint == "https://example.test/search"
    assert config.tools.exec.timeout_seconds == 45
    assert config.tools.exec.playwright_command_policy == "block"
    assert config.tools.exec.capture_full_output is False
    assert config.tools.exec.output_log_dir == "runtime/exec_logs"
    assert config.tools.exec.result_max_chars == 1200
    assert config.tools.exec.wait_status_interval_seconds == 9
    assert config.tools.exec.codex_evidence_required is False
    assert config.storage.backend == "sqlite"
    assert config.storage.sqlite.path == "runtime/fuanbot.db"
    assert config.storage.sqlite.journal_mode == "WAL"
    assert config.storage.sqlite.synchronous == "NORMAL"


def test_load_config_missing_file(tmp_path):
    config = load_config(tmp_path / "missing.json")
    assert config.agents.defaults.model == "glm-4.5"
    assert config.channels.discord.mention_only is True
    assert config.tools.exec.timeout_seconds == 60
    assert config.tools.exec.playwright_command_policy == "warn"
    assert config.tools.exec.capture_full_output is True
    assert config.tools.exec.output_log_dir == "logs/exec_output"
    assert config.tools.exec.result_max_chars == 4000
    assert config.tools.exec.wait_status_interval_seconds == 15
    assert config.tools.exec.codex_evidence_required is True
    assert config.control_plane.enabled is False
    assert config.control_plane.host == "127.0.0.1"
    assert config.control_plane.port == 8765
    assert config.control_plane.path == "/ws"
    assert config.web_console.enabled is False
    assert config.web_console.port == 8780
    assert config.web_console.path_prefix == ""
    assert config.storage.backend == "sqlite"
    assert config.storage.sqlite.path == "~/.fuanagent/data/fuanbot.db"
