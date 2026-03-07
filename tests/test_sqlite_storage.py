from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fuanagent.agent.loop import AgentLoop
from fuanagent.agent.memory import MemoryStore
from fuanagent.agent.tools.shell import ExecTool
from fuanagent.cli.commands import app
from fuanagent.providers.base import LLMProvider, LLMResponse
from fuanagent.session import SessionManager
from fuanagent.storage import SQLiteStore


class _EchoProvider(LLMProvider):
    async def chat(self, messages, tools, model, max_tokens, temperature):
        return LLMResponse(content="done")


def test_session_manager_sqlite_roundtrip(tmp_path: Path):
    sqlite = SQLiteStore(tmp_path / "fuanbot.db")
    manager = SessionManager(backend="sqlite", sqlite_store=sqlite)

    session = manager.get_or_create("discord:chan:s1")
    session.add_message("user", "hello")
    session.add_message("assistant", "hi")
    manager.save(session)

    loaded = manager.load("discord:chan:s1")
    assert loaded is not None
    assert loaded.key == "discord:chan:s1"
    assert len(loaded.messages) == 2
    assert loaded.messages[0]["content"] == "hello"

    assert manager.delete("discord:chan:s1")
    assert manager.load("discord:chan:s1") is None


def test_session_manager_sqlite_loads_legacy_jsonl_when_sqlite_missing(tmp_path: Path):
    sqlite = SQLiteStore(tmp_path / "fuanbot.db")
    manager = SessionManager(backend="sqlite", sqlite_store=sqlite)
    manager.sessions_dir = tmp_path / "sessions"
    manager.sessions_dir.mkdir(parents=True, exist_ok=True)

    legacy_manager = SessionManager()
    legacy_manager.sessions_dir = manager.sessions_dir
    legacy = legacy_manager.get_or_create("discord:chan:legacy")
    legacy.add_message("user", "hello from jsonl")
    legacy_manager.save(legacy)

    loaded = manager.load("discord:chan:legacy")

    assert loaded is not None
    assert loaded.messages[0]["content"] == "hello from jsonl"


def test_session_manager_sqlite_delete_also_removes_legacy_jsonl(tmp_path: Path):
    sqlite = SQLiteStore(tmp_path / "fuanbot.db")
    manager = SessionManager(backend="sqlite", sqlite_store=sqlite)
    manager.sessions_dir = tmp_path / "sessions"
    manager.sessions_dir.mkdir(parents=True, exist_ok=True)

    legacy_manager = SessionManager()
    legacy_manager.sessions_dir = manager.sessions_dir
    session = legacy_manager.get_or_create("discord:chan:legacy")
    session.add_message("user", "delete me")
    legacy_manager.save(session)

    legacy_path = manager._get_session_path("discord:chan:legacy")
    assert legacy_path.exists()

    assert manager.delete("discord:chan:legacy") is True
    assert legacy_path.exists() is False


def test_memory_store_sqlite_context(tmp_path: Path):
    sqlite = SQLiteStore(tmp_path / "fuanbot.db")
    store = MemoryStore(tmp_path, backend="sqlite", sqlite_store=sqlite)
    store.append_long_term("remember this", source="discord:chan")
    store.append_today("daily note")

    context = store.get_memory_context()
    assert "Long-term Memory" in context
    assert "remember this" in context
    assert "Today's Notes" in context
    assert "daily note" in context


def test_memory_store_sqlite_reads_legacy_files_when_sqlite_empty(tmp_path: Path):
    sqlite = SQLiteStore(tmp_path / "fuanbot.db")
    store = MemoryStore(tmp_path, backend="sqlite", sqlite_store=sqlite)
    store.memory_file.write_text("legacy memory", encoding="utf-8")
    store.get_today_file().write_text("legacy daily", encoding="utf-8")

    assert store.read_long_term() == "legacy memory"
    assert store.read_today() == "legacy daily"


@pytest.mark.asyncio
async def test_exec_tool_writes_audit_index_to_sqlite(tmp_path: Path):
    sqlite = SQLiteStore(tmp_path / "fuanbot.db")
    tool = ExecTool(tmp_path, audit_sink=sqlite.record_exec_audit)
    tool.set_context({"session_key": "cli:test", "channel": "cli", "chat_id": "room-1"})
    command = f'"{sys.executable}" -c "print(\'ok\')"'
    output = await tool.execute(command=command)
    assert "ok" in output

    rows = sqlite.query_exec_audits(session_key="cli:test", limit=5)
    assert len(rows) == 1
    assert rows[0]["status"] == "ok"
    assert rows[0]["output_file"]


@pytest.mark.asyncio
async def test_agent_loop_sqlite_backend_persists_session_and_memory(tmp_path: Path):
    db_path = tmp_path / "fuanbot.db"
    loop = AgentLoop(
        _EchoProvider(),
        workspace=tmp_path,
        model="glm-4.5",
        storage_backend="sqlite",
        storage_sqlite_path=str(db_path),
    )

    result = await loop.process_direct("把 habit-A 加入记忆", session_key="discord:chan:s1")
    assert "Saved to long-term memory" in result

    await loop.process_direct("hello", session_key="discord:chan:s1")
    sqlite = SQLiteStore(db_path)
    sessions = sqlite.query_sessions(session_key="discord:chan:s1", limit=10)
    memories = sqlite.query_memory(memory_type="long_term", keyword="habit-A", limit=10)

    assert len(sessions) > 0
    assert len(memories) == 1


def test_storage_query_and_export_cli(tmp_path: Path):
    db_path = tmp_path / "fuanbot.db"
    sqlite = SQLiteStore(db_path)
    sqlite.append_memory(memory_type="long_term", content="memory 1", source="test")
    sqlite.record_exec_audit(
        {
            "timestamp": "2026-02-17T00:00:00Z",
            "duration_ms": 10,
            "session_key": "discord:chan:s1",
            "channel": "discord",
            "chat_id": "chan",
            "sender_id": "u1",
            "command": "echo ok",
            "working_dir": str(tmp_path),
            "timeout_seconds": 60,
            "status": "ok",
            "exit_code": 0,
            "error": "",
            "output_file": str(tmp_path / "log.txt"),
        }
    )

    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "storage": {
                    "backend": "sqlite",
                    "sqlite": {
                        "path": str(db_path),
                        "journal_mode": "WAL",
                        "synchronous": "NORMAL",
                    },
                }
            }
        ),
        encoding="utf-8",
    )

    runner = CliRunner()
    query = runner.invoke(
        app,
        [
            "storage-query",
            "--config",
            str(config_path),
            "--kind",
            "memory",
            "--memory-type",
            "long_term",
        ],
    )
    assert query.exit_code == 0
    payload = json.loads(query.stdout)
    assert payload["count"] == 1

    output_path = tmp_path / "snapshot.json"
    export = runner.invoke(
        app,
        [
            "storage-export",
            "--config",
            str(config_path),
            "--output",
            str(output_path),
            "--limit",
            "50",
        ],
    )
    assert export.exit_code == 0
    assert output_path.exists()
