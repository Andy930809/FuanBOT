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
