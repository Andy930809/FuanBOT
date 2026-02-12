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
                        "allowGuilds": ["guild"],
                        "allowChannels": ["chan"],
                    }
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


def test_load_config_missing_file(tmp_path):
    config = load_config(tmp_path / "missing.json")
    assert config.agents.defaults.model == "glm-4.5"
