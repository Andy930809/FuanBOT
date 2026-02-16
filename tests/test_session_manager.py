from __future__ import annotations

import json
from pathlib import Path

from fuanagent.session.manager import SessionManager


def test_session_manager_save_load(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)

    manager = SessionManager()
    session = manager.get_or_create("cli:direct")
    session.add_message("user", "hello")
    session.add_message("assistant", "hi")
    manager.save(session)

    loaded = manager.load("cli:direct")
    assert loaded is not None
    assert loaded.key == "cli:direct"
    assert len(loaded.messages) == 2

    raw = (tmp_path / ".fuanagent" / "sessions" / "cli_direct.jsonl").read_text(
        encoding="utf-8"
    )
    first_line = json.loads(raw.splitlines()[0])
    assert first_line["_type"] == "metadata"


def test_session_manager_delete(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    manager = SessionManager()
    session = manager.get_or_create("discord:chan")
    session.add_message("user", "hello")
    manager.save(session)

    assert manager.delete("discord:chan")
    assert not (tmp_path / ".fuanagent" / "sessions" / "discord_chan.jsonl").exists()
