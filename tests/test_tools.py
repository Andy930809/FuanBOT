from __future__ import annotations

from pathlib import Path

import pytest

import sys

from fuanagent.agent.tools.filesystem import (
    EditFileTool,
    ListDirTool,
    ReadFileTool,
    WriteFileTool,
)
from fuanagent.agent.tools.registry import ToolRegistry
from fuanagent.agent.tools.shell import ExecTool
from fuanagent.agent.tools.message import MessageTool
from fuanagent.agent.tools.spawn import SpawnTool, SubagentAdapter


@pytest.mark.asyncio
async def test_write_then_read(tmp_path: Path):
    registry = ToolRegistry()
    registry.register(WriteFileTool(tmp_path))
    registry.register(ReadFileTool(tmp_path))

    write_result = await registry.execute(
        "write_file", {"path": "note.txt", "content": "hello"}
    )
    assert "Wrote" in write_result

    read_result = await registry.execute("read_file", {"path": "note.txt"})
    assert read_result == "hello"


@pytest.mark.asyncio
async def test_path_outside_workspace(tmp_path: Path):
    tool = ReadFileTool(tmp_path)
    with pytest.raises(ValueError):
        await tool.execute("../outside.txt")


@pytest.mark.asyncio
async def test_edit_file(tmp_path: Path):
    tool = EditFileTool(tmp_path)
    file_path = tmp_path / "note.txt"
    file_path.write_text("hello world", encoding="utf-8")

    result = await tool.execute(
        path="note.txt",
        old_text="world",
        new_text="agent",
        count=1,
    )

    assert result == "OK"
    assert file_path.read_text(encoding="utf-8") == "hello agent"


@pytest.mark.asyncio
async def test_list_dir(tmp_path: Path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")

    tool = ListDirTool(tmp_path)
    listing = await tool.execute()

    assert "a.txt" in listing
    assert "sub/" in listing


@pytest.mark.asyncio
async def test_exec_tool(tmp_path: Path):
    tool = ExecTool(tmp_path)
    command = f'"{sys.executable}" -c "print(\'ok\')"'
    output = await tool.execute(command=command)
    assert output.strip().endswith("ok")


@pytest.mark.asyncio
async def test_message_tool_placeholder():
    tool = MessageTool()
    result = await tool.execute(content="hi")
    assert "Not implemented" in result


@pytest.mark.asyncio
async def test_spawn_tool():
    class FakeManager:
        def spawn(self, task, session_key, label=""):
            assert task == "do thing"
            assert session_key == "cli:test"
            return "subagent-1"

    adapter = SubagentAdapter()
    adapter.attach(FakeManager())
    adapter.set_session_key("cli:test")
    tool = SpawnTool(adapter)
    result = await tool.execute(task="do thing")
    assert "subagent-1" in result
