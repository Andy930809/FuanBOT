"""Agent loop implementation."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from fuanagent.bus import InboundMessage, MessageBus, OutboundMessage
from fuanagent.providers.base import LLMProvider, LLMResponse
from fuanagent.session import Session, SessionManager
from fuanagent.storage import SQLiteStore
from fuanagent.trace import TraceLogger

from .context import ContextBuilder
from .subagent import AgentFactory, SubagentManager
from .tools.filesystem import EditFileTool, ListDirTool, ReadFileTool, WriteFileTool
from .tools.registry import ToolRegistry
from .tools.message import MessageTool
from .tools.shell import ExecTool
from .tools.spawn import SpawnTool, SubagentAdapter, SubagentStatusTool
from .tools.web import WebFetchTool, WebSearchTool


class AgentLoop:
    def __init__(
        self,
        provider: LLMProvider,
        workspace: Path,
        model: str,
        max_iterations: int = 10,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        trace_enabled: bool = False,
        trace_echo: bool = True,
        web_enabled: bool = False,
        web_search_endpoint: str | None = None,
        web_api_key: str | None = None,
        web_timeout_seconds: int = 15,
        web_user_agent: str = "FuanAgent/0.1",
        exec_audit_enabled: bool = True,
        exec_audit_path: str | None = None,
        exec_timeout_seconds: int = 60,
        playwright_command_policy: str = "warn",
        exec_capture_full_output: bool = True,
        exec_output_log_dir: str | None = None,
        exec_result_max_chars: int = 4000,
        exec_wait_status_interval_seconds: float = 15.0,
        exec_codex_evidence_required: bool = True,
        storage_backend: str = "jsonl",
        storage_sqlite_path: str | None = None,
        storage_sqlite_journal_mode: str = "WAL",
        storage_sqlite_synchronous: str = "NORMAL",
    ) -> None:
        self.provider = provider
        self.workspace = workspace.expanduser().resolve()
        self.model = model
        self.max_iterations = max_iterations
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.web_enabled = web_enabled
        self.web_search_endpoint = web_search_endpoint
        self.web_api_key = web_api_key
        self.web_timeout_seconds = web_timeout_seconds
        self.web_user_agent = web_user_agent
        self.exec_audit_enabled = exec_audit_enabled
        self.exec_audit_path = exec_audit_path
        self.exec_timeout_seconds = exec_timeout_seconds
        self.playwright_command_policy = playwright_command_policy
        self.exec_capture_full_output = exec_capture_full_output
        self.exec_output_log_dir = exec_output_log_dir
        self.exec_result_max_chars = exec_result_max_chars
        self.exec_wait_status_interval_seconds = exec_wait_status_interval_seconds
        self.exec_codex_evidence_required = exec_codex_evidence_required
        self.storage_backend = str(storage_backend or "jsonl").strip().lower()
        sqlite_path = storage_sqlite_path or "~/.fuanagent/data/fuanbot.db"
        self.storage_sqlite_path = sqlite_path
        self.storage_sqlite_journal_mode = storage_sqlite_journal_mode
        self.storage_sqlite_synchronous = storage_sqlite_synchronous
        self.sqlite_store = (
            SQLiteStore(
                Path(sqlite_path),
                journal_mode=storage_sqlite_journal_mode,
                synchronous=storage_sqlite_synchronous,
            )
            if self.storage_backend == "sqlite"
            else None
        )

        self.sessions = SessionManager(
            backend=self.storage_backend,
            sqlite_store=self.sqlite_store,
        )
        self.context = ContextBuilder(
            self.workspace,
            storage_backend=self.storage_backend,
            sqlite_store=self.sqlite_store,
        )
        self.tools = ToolRegistry()
        self.subagents = SubagentManager(
            AgentFactory(self),
            status_interval_seconds=float(self.exec_wait_status_interval_seconds),
        )
        self.trace = TraceLogger(enabled=trace_enabled, echo=trace_echo)
        self._runtime_bus: MessageBus | None = None
        self._register_default_tools()

    def clone_for_subagent(self) -> "AgentLoop":
        return AgentLoop(
            provider=self.provider,
            workspace=self.workspace,
            model=self.model,
            max_iterations=self.max_iterations,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            trace_enabled=self.trace.enabled,
            trace_echo=self.trace.echo,
            web_enabled=self.web_enabled,
            web_search_endpoint=self.web_search_endpoint,
            web_api_key=self.web_api_key,
            web_timeout_seconds=self.web_timeout_seconds,
            web_user_agent=self.web_user_agent,
            exec_audit_enabled=self.exec_audit_enabled,
            exec_audit_path=self.exec_audit_path,
            exec_timeout_seconds=self.exec_timeout_seconds,
            playwright_command_policy=self.playwright_command_policy,
            exec_capture_full_output=self.exec_capture_full_output,
            exec_output_log_dir=self.exec_output_log_dir,
            exec_result_max_chars=self.exec_result_max_chars,
            exec_wait_status_interval_seconds=self.exec_wait_status_interval_seconds,
            exec_codex_evidence_required=self.exec_codex_evidence_required,
            storage_backend=self.storage_backend,
            storage_sqlite_path=self.storage_sqlite_path,
            storage_sqlite_journal_mode=self.storage_sqlite_journal_mode,
            storage_sqlite_synchronous=self.storage_sqlite_synchronous,
        )

    def _register_default_tools(self) -> None:
        self.tools.register(ReadFileTool(self.workspace))
        self.tools.register(WriteFileTool(self.workspace))
        self.tools.register(EditFileTool(self.workspace))
        self.tools.register(ListDirTool(self.workspace))
        self.tools.register(
            ExecTool(
                self.workspace,
                timeout_seconds=self.exec_timeout_seconds,
                audit_enabled=self.exec_audit_enabled,
                audit_path=Path(self.exec_audit_path).expanduser()
                if self.exec_audit_path
                else None,
                playwright_command_policy=self.playwright_command_policy,
                capture_full_output=self.exec_capture_full_output,
                output_log_dir=Path(self.exec_output_log_dir).expanduser()
                if self.exec_output_log_dir
                else None,
                result_max_chars=self.exec_result_max_chars,
                codex_evidence_required=self.exec_codex_evidence_required,
                audit_sink=self.sqlite_store.record_exec_audit if self.sqlite_store else None,
            )
        )
        self.tools.register(MessageTool())
        self.tools.register(
            WebSearchTool(
                enabled=self.web_enabled,
                endpoint=self.web_search_endpoint,
                api_key=self.web_api_key,
                timeout_seconds=self.web_timeout_seconds,
            )
        )
        self.tools.register(
            WebFetchTool(
                enabled=self.web_enabled,
                timeout_seconds=self.web_timeout_seconds,
                user_agent=self.web_user_agent,
            )
        )
        spawn_adapter = SubagentAdapter()
        spawn_adapter.attach(self.subagents)
        self.tools.register(SpawnTool(spawn_adapter))
        self.tools.register(SubagentStatusTool(spawn_adapter))

    async def process_direct(self, content: str, session_key: str = "cli:direct") -> str:
        memory_hit = self._handle_memory_intent(content, session_key)
        if memory_hit:
            return memory_hit

        session = self.sessions.get_or_create(session_key)
        messages = self.context.build_messages(
            history=session.get_history(),
            current_message=content,
        )
        self.trace.log(
            f"Session {session_key} start: messages={len(messages)} user_len={len(content)}"
        )
        return await self._run_loop(
            messages,
            session,
            content,
            tool_context={"session_key": session_key},
        )

    async def run(self, bus: MessageBus) -> None:
        self._runtime_bus = bus
        while True:
            inbound = await bus.consume_inbound()
            response = await self.process_inbound(inbound)
            await bus.publish_outbound(response)

    async def process_inbound(self, inbound: InboundMessage) -> OutboundMessage:
        tool_context = self._build_tool_context(inbound)

        if inbound.metadata.get("action") == "reset":
            self.sessions.delete(inbound.session_key)
            return OutboundMessage(
                channel=inbound.channel,
                chat_id=inbound.chat_id,
                content="Conversation reset.",
                reply_to=inbound.metadata.get("reply_to"),
                metadata=inbound.metadata,
            )

        approved_command = self._parse_exec_approval_command(inbound.content)
        if approved_command:
            await self._emit_status(
                tool_context,
                f"[Plan] 收到审批，准备执行命令并等待结果: {approved_command}",
            )
            result = await self.tools.execute(
                "exec",
                {"command": approved_command},
                context={**tool_context, "exec_approved": True},
            )
            return OutboundMessage(
                channel=inbound.channel,
                chat_id=inbound.chat_id,
                content=(
                    "[Action] 执行工具: exec\n"
                    f"[Command] {approved_command}\n"
                    "[Result]\n"
                    f"{result}"
                ),
                reply_to=inbound.metadata.get("reply_to"),
                metadata=inbound.metadata,
            )

        memory_hit = self._handle_memory_intent(inbound.content, inbound.session_key)
        if memory_hit:
            return OutboundMessage(
                channel=inbound.channel,
                chat_id=inbound.chat_id,
                content=memory_hit,
                reply_to=inbound.metadata.get("reply_to"),
                metadata=inbound.metadata,
            )

        if not inbound.metadata.get("reply_to"):
            await self._emit_status(
                tool_context,
                "[Status] 请求已接收，正在分析问题并选择工具，请稍候。",
            )

        session = self.sessions.get_or_create(inbound.session_key)
        messages = self.context.build_messages(
            history=session.get_history(),
            current_message=inbound.content,
        )
        self.trace.log(
            f"Inbound {inbound.session_key}: messages={len(messages)} user_len={len(inbound.content)}"
        )
        content = await self._run_loop(
            messages,
            session,
            inbound.content,
            tool_context=tool_context,
        )
        return OutboundMessage(
            channel=inbound.channel,
            chat_id=inbound.chat_id,
            content=content,
            reply_to=inbound.metadata.get("reply_to"),
            metadata=inbound.metadata,
        )

    async def _run_loop(
        self,
        messages: List[Dict[str, Any]],
        session: Session,
        user_content: str,
        tool_context: Dict[str, Any] | None = None,
    ) -> str:
        for _ in range(self.max_iterations):
            self.trace.log(
                f"LLM call: messages={len(messages)} tools={len(self.tools.get_definitions())}"
            )
            response = await self._call_llm(messages)
            if response.has_tool_calls:
                self.trace.log(
                    f"LLM tool_calls={len(response.tool_calls)} content_len={len(response.content or '')}"
                )
                messages = self._append_tool_calls(messages, response)
                messages = await self._execute_tools(
                    messages,
                    response,
                    tool_context or {"session_key": session.key},
                )
                continue

            final_content = response.content or ""
            self.trace.log(f"LLM reply content_len={len(final_content)}")
            session.add_message("user", user_content)
            session.add_message("assistant", final_content)
            self.sessions.save(session)
            return final_content

        self.trace.log("Max iterations reached")
        return "Error: Max iterations reached"

    async def _call_llm(self, messages: List[Dict[str, Any]]) -> LLMResponse:
        return await self.provider.chat(
            messages=messages,
            tools=self.tools.get_definitions(),
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )

    def _append_tool_calls(
        self, messages: List[Dict[str, Any]], response: LLMResponse
    ) -> List[Dict[str, Any]]:
        tool_calls = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.name,
                    "arguments": json.dumps(call.arguments),
                },
            }
            for call in response.tool_calls
        ]

        messages.append(
            {
                "role": "assistant",
                "content": response.content or "",
                "tool_calls": tool_calls,
            }
        )
        return messages

    async def _execute_tools(
        self,
        messages: List[Dict[str, Any]],
        response: LLMResponse,
        tool_context: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        if "session_key" not in tool_context:
            tool_context["session_key"] = ""
        for call in response.tool_calls:
            await self._emit_status(
                tool_context,
                self._format_tool_start_message(call.name, call.arguments),
            )
            self.trace.log(
                f"Tool call: {call.name} args_len={len(json.dumps(call.arguments))}"
            )
            result = await self._execute_tool_with_wait_status(
                tool_name=call.name,
                arguments=call.arguments,
                tool_context=tool_context,
            )
            self.trace.log(f"Tool result: {call.name} result_len={len(result)}")
            await self._emit_status(
                tool_context,
                self._format_tool_result_message(call.name, result),
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "name": call.name,
                    "content": result or "OK",
                }
            )
        return messages

    async def _execute_tool_with_wait_status(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        tool_context: Dict[str, Any],
    ) -> str:
        interval = float(self.exec_wait_status_interval_seconds)
        if interval <= 0:
            return await self.tools.execute(tool_name, arguments, context=tool_context)

        task = asyncio.create_task(
            self.tools.execute(tool_name, arguments, context=tool_context)
        )
        waited_seconds = 0.0
        while True:
            try:
                return await asyncio.wait_for(asyncio.shield(task), timeout=interval)
            except asyncio.TimeoutError:
                waited_seconds += interval
                await self._emit_status(
                    tool_context,
                    self._format_tool_waiting_message(tool_name, waited_seconds),
                )

    def _handle_memory_intent(self, text: str, source: str) -> str | None:
        match = re.search(
            r"(?:把|请把|請把|将)\s*(.+?)\s*(?:加入|存入|写入|寫入)(?:记忆|記憶)",
            text.strip(),
        )
        if not match:
            return None

        memory_content = match.group(1).strip().strip("'\"")
        if not memory_content:
            return "Error: memory content is empty"

        self.context.memory.append_long_term(memory_content, source=source)
        return f"Saved to long-term memory: {memory_content}"

    def _parse_exec_approval_command(self, text: str) -> str | None:
        stripped = text.strip()
        prefixes = ("批准执行 ", "approve exec ", "/approve_exec ")
        for prefix in prefixes:
            if stripped.lower().startswith(prefix.lower()):
                command = stripped[len(prefix) :].strip()
                return command if command else None
        return None

    def _build_tool_context(self, inbound: InboundMessage) -> Dict[str, Any]:
        return {
            "session_key": inbound.session_key,
            "channel": inbound.channel,
            "chat_id": inbound.chat_id,
            "sender_id": inbound.sender_id,
            "metadata": inbound.metadata,
            "bus": self._runtime_bus,
        }

    async def _emit_status(self, tool_context: Dict[str, Any], content: str) -> None:
        bus = tool_context.get("bus")
        channel = tool_context.get("channel")
        chat_id = tool_context.get("chat_id")
        metadata = tool_context.get("metadata") or {}

        if not isinstance(bus, MessageBus):
            return
        if not isinstance(channel, str) or not isinstance(chat_id, str):
            return
        if metadata.get("reply_to"):
            return

        await bus.publish_outbound(
            OutboundMessage(
                channel=channel,
                chat_id=chat_id,
                content=content,
                metadata={"source": "agent_status"},
            )
        )

    def _format_tool_start_message(self, tool_name: str, args: Dict[str, Any]) -> str:
        if tool_name == "exec":
            command = str(args.get("command", "")).strip()
            return (
                "[Action] 选择工具: exec\n"
                f"[Command] {command}\n"
                "[Status] 正在执行并等待命令结果..."
            )
        return f"[Action] 选择工具: {tool_name}\n[Status] 正在执行并等待结果..."

    def _format_tool_result_message(self, tool_name: str, result: str) -> str:
        if tool_name == "exec":
            return self._format_exec_result_message(result)
        compact = " ".join((result or "").split())
        preview = compact[:240]
        return f"[Result] 工具 {tool_name} 执行完成: {preview}"

    def _format_tool_waiting_message(self, tool_name: str, waited_seconds: float) -> str:
        waited = max(1, int(waited_seconds))
        if tool_name == "exec":
            return f"[Status] 命令仍在执行，已等待 {waited}s，请稍候..."
        return f"[Status] 工具 {tool_name} 仍在执行，已等待 {waited}s，请稍候..."

    def _format_exec_result_message(self, result: str) -> str:
        output_file = self._extract_evidence_field(result, "output_file")
        exit_code = self._extract_evidence_field(result, "exit_code")
        body = result
        if "\n[Evidence]\n" in result:
            body = result.split("\n[Evidence]\n", 1)[0]
        preview = " ".join(body.split())[:240]
        lines = ["[Result] 工具 exec 执行完成"]
        if exit_code is not None and exit_code != "":
            lines.append(f"[ExitCode] {exit_code}")
        if output_file:
            lines.append(f"[OutputLog] {output_file}")
        if preview:
            lines.append(f"[Preview] {preview}")
        return "\n".join(lines)

    def _extract_evidence_field(self, result: str, field: str) -> str | None:
        match = re.search(rf"^{re.escape(field)}=(.+)$", result, flags=re.MULTILINE)
        if not match:
            return None
        return match.group(1).strip()
