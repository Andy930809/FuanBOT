from __future__ import annotations

import pytest

from fuanagent.agent.tools.web import WebFetchTool, WebSearchTool


@pytest.mark.asyncio
async def test_web_search_disabled():
    tool = WebSearchTool(enabled=False)
    result = await tool.execute(query="python")
    assert "disabled" in result


@pytest.mark.asyncio
async def test_web_search_formats_results():
    tool = WebSearchTool(enabled=True, endpoint="https://example.test/search")

    async def fake_get_json(url, params, headers):
        assert url == "https://example.test/search"
        assert params["q"] == "python"
        return {
            "results": [
                {
                    "title": "Python",
                    "url": "https://python.org",
                    "snippet": "Official website",
                }
            ]
        }

    tool._http_get_json = fake_get_json  # type: ignore[method-assign]
    result = await tool.execute(query="python")
    assert "Python" in result
    assert "https://python.org" in result


@pytest.mark.asyncio
async def test_web_fetch_compacts_text():
    tool = WebFetchTool(enabled=True)

    async def fake_get_text(url):
        assert url == "https://example.test/page"
        return "hello    world\n\nnext line"

    tool._http_get_text = fake_get_text  # type: ignore[method-assign]
    result = await tool.execute(url="https://example.test/page", max_chars=40)
    assert result == "hello world next line"
