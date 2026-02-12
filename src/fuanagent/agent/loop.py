"""Agent loop implementation."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from fuanagent.bus import InboundMessage, MessageBus, OutboundMessage
from fuanagent.providers.base import LLMProvider, LLMResponse
from fuanagent.session import Session, SessionManager
from fuanagent.trace import TraceLogger

from .context import ContextBuilder
from .subagent import AgentFactory, SubagentManager
from .tools.filesystem import EditFileTool, ListDirTool, ReadFileTool, WriteFileTool
from .tools.registry import ToolRegistry
from .tools.message import MessageTool
from .tools.shell import ExecTool
from .tools.spawn import SpawnTool, SubagentAdapter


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
    ) -> None:
        self.provider = provider
        self.workspace = workspace.expanduser().resolve()
        self.model = model
        self.max_iterations = max_iterations
        self.max_tokens = max_tokens
        self.temperature = temperature

        self.sessions = SessionManager()
        self.context = ContextBuilder(self.workspace)
        self.tools = ToolRegistry()
        self.subagents = SubagentManager(AgentFactory(self))
        self.trace = TraceLogger(enabled=trace_enabled, echo=trace_echo)
        self._register_default_tools()

    def _register_default_tools(self) -> None:
        self.tools.register(ReadFileTool(self.workspace))
        self.tools.register(WriteFileTool(self.workspace))
        self.tools.register(EditFileTool(self.workspace))
        self.tools.register(ListDirTool(self.workspace))
        self.tools.register(ExecTool(self.workspace))
        self.tools.register(MessageTool())
        spawn_adapter = SubagentAdapter()
        spawn_adapter.attach(self.subagents)
        self.tools.register(SpawnTool(spawn_adapter))

    async def process_direct(self, content: str, session_key: str = "cli:direct") -> str:
        session = self.sessions.get_or_create(session_key)
        messages = self.context.build_messages(
            history=session.get_history(),
            current_message=content,
        )
        self.trace.log(
            f"Session {session_key} start: messages={len(messages)} user_len={len(content)}"
        )
        return await self._run_loop(messages, session, content)

    async def run(self, bus: MessageBus) -> None:
        while True:
            inbound = await bus.consume_inbound()
            response = await self.process_inbound(inbound)
            await bus.publish_outbound(response)

    async def process_inbound(self, inbound: InboundMessage) -> OutboundMessage:
        session = self.sessions.get_or_create(inbound.session_key)
        messages = self.context.build_messages(
            history=session.get_history(),
            current_message=inbound.content,
        )
        self.trace.log(
            f"Inbound {inbound.session_key}: messages={len(messages)} user_len={len(inbound.content)}"
        )
        content = await self._run_loop(messages, session, inbound.content)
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
                messages = await self._execute_tools(messages, response, session.key)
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
                "content": response.content,
                "tool_calls": tool_calls,
            }
        )
        return messages

    async def _execute_tools(
        self,
        messages: List[Dict[str, Any]],
        response: LLMResponse,
        session_key: str,
    ) -> List[Dict[str, Any]]:
        for call in response.tool_calls:
            self.trace.log(
                f"Tool call: {call.name} args_len={len(json.dumps(call.arguments))}"
            )
            result = await self.tools.execute(
                call.name,
                call.arguments,
                context={"session_key": session_key},
            )
            self.trace.log(f"Tool result: {call.name} result_len={len(result)}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": result,
                }
            )
        return messages
