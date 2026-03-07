from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import sys

from fuanagent.bus import MessageBus
from fuanagent.agent.tools.filesystem import (
    EditFileTool,
    ListDirTool,
    ReadFileTool,
    WriteFileTool,
)
from fuanagent.agent.tools.registry import ToolRegistry
from fuanagent.agent.tools.shell import ExecTool
from fuanagent.agent.tools.message import MessageTool
from fuanagent.agent.tools.spawn import SpawnTool, SubagentAdapter, SubagentStatusTool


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
    tool.set_context({"session_key": "cli:test", "channel": "cli", "sender_id": "tester"})
    command = f'"{sys.executable}" -c "print(\'ok\')"'
    output = await tool.execute(command=command)
    assert "ok" in output
    assert "[Evidence]" in output
    log_match = re.search(r"^output_file=(.+)$", output, flags=re.MULTILINE)
    assert log_match is not None
    output_file = Path(log_match.group(1).strip())
    assert output_file.exists()
    assert "ok" in output_file.read_text(encoding="utf-8")

    audit_path = tmp_path / "logs" / "exec_audit.jsonl"
    assert audit_path.exists()
    lines = audit_path.read_text(encoding="utf-8").splitlines()
    payload = json.loads(lines[-1])
    assert payload["session_key"] == "cli:test"
    assert payload["status"] == "ok"


@pytest.mark.asyncio
async def test_exec_tool_codex_output_captured_when_capture_disabled(tmp_path: Path):
    tool = ExecTool(tmp_path, capture_full_output=False, codex_evidence_required=True)
    command = 'codex --version'
    output = await tool.execute(command=command)

    assert "output_file=" in output
    log_match = re.search(r"^output_file=(.+)$", output, flags=re.MULTILINE)
    assert log_match is not None
    output_file = Path(log_match.group(1).strip())
    assert output_file.exists()


@pytest.mark.asyncio
async def test_exec_tool_playwright_block_policy(tmp_path: Path):
    tool = ExecTool(tmp_path, playwright_command_policy="block")
    result = await tool.execute(command="python -m playwright --version")
    assert "Command blocked" in result
    assert "playwright-cli" in result

    audit_path = tmp_path / "logs" / "exec_audit.jsonl"
    payload = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[-1])
    assert payload["status"] == "blocked"
    assert payload["policy_action"] == "playwright_block"


@pytest.mark.asyncio
async def test_exec_tool_playwright_warn_policy(tmp_path: Path):
    tool = ExecTool(tmp_path, playwright_command_policy="warn")
    result = await tool.execute(command="python -m playwright run")
    assert "Warning: Non-playwright-cli command detected" in result

    audit_path = tmp_path / "logs" / "exec_audit.jsonl"
    payload = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[-1])
    assert payload["policy_action"] == "playwright_warn"


@pytest.mark.asyncio
async def test_exec_tool_warns_for_high_risk_pipe_command(tmp_path: Path):
    tool = ExecTool(tmp_path)
    result = await tool.execute(command="echo Write-Output ok | powershell -Command -")

    assert "Warning: High-risk command detected" in result
    assert "ok" in result

    audit_path = tmp_path / "logs" / "exec_audit.jsonl"
    payload = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[-1])
    assert payload["status"] == "ok"
    assert payload["policy_action"] == "high_risk_warn"


@pytest.mark.asyncio
async def test_exec_tool_uses_default_timeout_from_configured_constructor(tmp_path: Path):
    tool = ExecTool(tmp_path, timeout_seconds=1)
    command = f'"{sys.executable}" -c "import time; time.sleep(2)"'

    result = await tool.execute(command=command)

    assert "Timeout after 1s" in result

    audit_path = tmp_path / "logs" / "exec_audit.jsonl"
    payload = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[-1])
    assert payload["status"] == "timeout"
    assert payload["timeout_seconds"] == 1


@pytest.mark.asyncio
async def test_exec_tool_truncates_large_result_but_keeps_full_output_file(tmp_path: Path):
    tool = ExecTool(tmp_path, result_max_chars=120)
    payload_text = "A" * 400
    command = f'"{sys.executable}" -c "print(\'{payload_text}\')"'

    result = await tool.execute(command=command)

    assert "[Output truncated]" in result
    assert "shown_chars=120" in result
    assert "total_chars=" in result
    log_match = re.search(r"^output_file=(.+)$", result, flags=re.MULTILINE)
    assert log_match is not None
    output_file = Path(log_match.group(1).strip())
    full_output = output_file.read_text(encoding="utf-8")
    assert payload_text in full_output


@pytest.mark.asyncio
async def test_exec_tool_requires_approval_for_destructive_command(tmp_path: Path):
    tool = ExecTool(tmp_path)
    result = await tool.execute(command="git reset --hard")
    assert "Approval required" in result
    assert "批准执行" in result

    audit_path = tmp_path / "logs" / "exec_audit.jsonl"
    payload = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[-1])
    assert payload["status"] == "approval_required"
    assert payload["policy_action"] == "approval_required"


@pytest.mark.asyncio
async def test_exec_tool_runs_after_approval_context(tmp_path: Path):
    tool = ExecTool(tmp_path)
    tool.set_context({"exec_approved": True})
    result = await tool.execute(command="git reset --hard")
    assert "Approval required" not in result


def test_exec_tool_playwright_rewrite_version():
    tool = ExecTool(Path("."))
    assert (
        tool._rewrite_playwright_command("python -m playwright --version")
        == "playwright-cli --version"
    )
    assert (
        tool._rewrite_playwright_command("npx playwright --version")
        == "playwright-cli --version"
    )


def test_exec_tool_decode_output_gbk():
    tool = ExecTool(Path("."))
    raw = "卷中文目录".encode("gbk")
    decoded = tool._decode_output(raw)
    assert decoded == "卷中文目录"


@pytest.mark.asyncio
async def test_message_tool_send_current_channel():
    bus = MessageBus()
    tool = MessageTool()
    tool.set_context(
        {
            "bus": bus,
            "channel": "discord",
            "chat_id": "chan-1",
            "session_key": "discord:chan-1",
        }
    )
    result = await tool.execute(content="hi")
    assert result == "OK: message sent"

    outbound = await bus.consume_outbound()
    assert outbound.channel == "discord"
    assert outbound.chat_id == "chan-1"
    assert outbound.content == "hi"


@pytest.mark.asyncio
async def test_message_tool_without_runtime_context():
    tool = MessageTool()
    result = await tool.execute(content="hi")
    assert "unavailable outside gateway runtime" in result


@pytest.mark.asyncio
async def test_spawn_tool():
    class FakeManager:
        def spawn(
            self,
            task,
            session_key,
            label="",
            reuse_if_running=True,
            timeout_seconds=None,
            notify_context=None,
        ):
            assert task == "do thing"
            assert session_key == "cli:test"
            assert reuse_if_running is True
            assert timeout_seconds is None
            assert notify_context is None
            return "subagent-1"

    adapter = SubagentAdapter()
    adapter.attach(FakeManager())
    adapter.set_session_key("cli:test")
    tool = SpawnTool(adapter)
    result = await tool.execute(task="do thing")
    assert "subagent-1" in result


@pytest.mark.asyncio
async def test_spawn_tool_passes_runtime_notify_context():
    class FakeManager:
        def spawn(
            self,
            task,
            session_key,
            label="",
            reuse_if_running=True,
            timeout_seconds=None,
            notify_context=None,
        ):
            assert task == "do thing"
            assert session_key == "cli:test"
            assert timeout_seconds == 12
            assert notify_context == {
                "bus": bus,
                "channel": "discord",
                "chat_id": "chan-1",
            }
            return "subagent-2"

    bus = MessageBus()
    adapter = SubagentAdapter()
    adapter.attach(FakeManager())
    tool = SpawnTool(adapter)
    tool.set_context(
        {
            "bus": bus,
            "channel": "discord",
            "chat_id": "chan-1",
            "session_key": "cli:test",
        }
    )
    tool.set_session_key("cli:test")

    result = await tool.execute(task="do thing", timeout_seconds=12)
    assert "subagent-2" in result


@pytest.mark.asyncio
async def test_subagent_status_tool():
    class FakeManager:
        def active_count(self):
            return 2

        def list_tasks(self, include_done=True, limit=5):
            assert include_done is False
            assert limit == 3
            return [
                {
                    "task_id": "subagent-1",
                    "label": "scan",
                    "session_key": "cli:test",
                    "status": "running",
                    "result_preview": "",
                    "error": "",
                }
            ]

        def get_result(self, task_id):
            assert task_id == "subagent-1"
            return {
                "task_id": "subagent-1",
                "label": "scan",
                "session_key": "cli:test",
                "status": "running",
                "result": "",
                "error": "",
            }

    adapter = SubagentAdapter()
    adapter.attach(FakeManager())
    tool = SubagentStatusTool(adapter)
    output = await tool.execute(task_id="subagent-1", include_done=False, limit=3)
    payload = json.loads(output)
    assert payload["active_count"] == 2
    assert payload["tasks"][0]["task_id"] == "subagent-1"
    assert payload["task"]["task_id"] == "subagent-1"
