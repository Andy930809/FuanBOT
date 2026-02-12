from __future__ import annotations

import types

import pytest

from fuanagent.providers.litellm_provider import LiteLLMProvider


class FakeToolCall:
    def __init__(self, call_id, name, arguments):
        self.id = call_id
        self.function = types.SimpleNamespace(
            name=name,
            arguments=arguments,
        )


class FakeChoice:
    def __init__(self, message):
        self.message = message
        self.finish_reason = "stop"


class FakeResponse:
    def __init__(self, message):
        self.choices = [FakeChoice(message)]
        self.usage = types.SimpleNamespace(
            prompt_tokens=1,
            completion_tokens=1,
            total_tokens=2,
        )


@pytest.mark.asyncio
async def test_provider_parses_tool_calls(monkeypatch):
    async def fake_acompletion(**_kwargs):
        message = types.SimpleNamespace(
            content="",
            tool_calls=[
                FakeToolCall("call-1", "read_file", "{\"path\": \"a.txt\"}"),
            ],
        )
        return FakeResponse(message)

    monkeypatch.setattr(
        "fuanagent.providers.litellm_provider.acompletion", fake_acompletion
    )

    provider = LiteLLMProvider(api_key="test", api_base="http://test", default_model="glm-4.5")
    result = await provider.chat(
        messages=[{"role": "user", "content": "hi"}],
        tools=[{"type": "function", "function": {"name": "read_file", "parameters": {}}}],
        model="glm-4.5",
        max_tokens=10,
        temperature=0.0,
    )

    assert result.has_tool_calls
    assert result.tool_calls[0].name == "read_file"
    assert result.tool_calls[0].arguments == {"path": "a.txt"}


@pytest.mark.asyncio
async def test_provider_prefixes_model_for_openai_base(monkeypatch):
    captured = {}

    async def fake_acompletion(**kwargs):
        captured.update(kwargs)
        message = types.SimpleNamespace(content="ok", tool_calls=[])
        return FakeResponse(message)

    monkeypatch.setattr(
        "fuanagent.providers.litellm_provider.acompletion", fake_acompletion
    )

    provider = LiteLLMProvider(
        api_key="test",
        api_base="http://test",
        default_model="glm-4.5",
    )

    await provider.chat(
        messages=[{"role": "user", "content": "hi"}],
        tools=None,
        model="glm-4.5",
        max_tokens=10,
        temperature=0.0,
    )

    assert captured["model"] == "openai/glm-4.5"
