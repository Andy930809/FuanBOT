"""LiteLLM provider implementation."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from litellm import acompletion

from .base import LLMProvider, LLMResponse, ToolCallRequest


class LiteLLMProvider(LLMProvider):
    def __init__(
        self,
        api_key: Optional[str],
        api_base: Optional[str],
        default_model: str,
    ) -> None:
        self.api_key = api_key or os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY")
        self.api_base = api_base or os.getenv("API_BASE") or os.getenv("OPENAI_API_BASE")
        self.default_model = default_model
        self._disable_async_logging()

    def _disable_async_logging(self) -> None:
        try:
            import litellm

            litellm.success_callback = []
            litellm._async_success_callback = []
        except Exception:
            return

    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]],
        model: str,
        max_tokens: int,
        temperature: float,
    ) -> LLMResponse:
        model_name = self._normalize_model(model or self.default_model)
        payload: Dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        if self.api_key:
            payload["api_key"] = self.api_key

        if self.api_base:
            payload["api_base"] = self.api_base

        response = await acompletion(**payload)
        return self._parse_response(response)

    def _normalize_model(self, model_name: str) -> str:
        if self.api_base and "/" not in model_name:
            return f"openai/{model_name}"
        return model_name

    def _parse_response(self, response: Any) -> LLMResponse:
        choice = response.choices[0]
        message = choice.message

        content = getattr(message, "content", None)
        tool_calls = self._parse_tool_calls(getattr(message, "tool_calls", None))

        usage = {}
        if hasattr(response, "usage") and response.usage:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }

        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            finish_reason=choice.finish_reason or "stop",
            usage=usage,
        )

    def _parse_tool_calls(self, raw_calls: Any) -> List[ToolCallRequest]:
        if not raw_calls:
            return []

        tool_calls: List[ToolCallRequest] = []
        for call in raw_calls:
            arguments = call.function.arguments
            if isinstance(arguments, str):
                arguments = json.loads(arguments) if arguments else {}

            tool_calls.append(
                ToolCallRequest(
                    id=call.id,
                    name=call.function.name,
                    arguments=arguments,
                )
            )

        return tool_calls
