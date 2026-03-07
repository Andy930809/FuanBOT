"""Web search and fetch tools."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx

from fuanagent.access import validate_public_http_url

from .base import Tool


class WebSearchTool(Tool):
    name = "web_search"
    description = "Search the web with a configured provider endpoint"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "top_k": {"type": "integer", "minimum": 1, "maximum": 10},
        },
        "required": ["query"],
    }

    def __init__(
        self,
        enabled: bool = False,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout_seconds: int = 15,
    ) -> None:
        self._enabled = enabled
        self._endpoint = endpoint
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds

    async def execute(self, query: str, top_k: int = 5) -> str:
        if not self._enabled:
            return "Error: web_search is disabled"
        if not self._endpoint:
            return "Error: web_search provider is not configured"

        headers: Dict[str, str] = {}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        try:
            payload = await self._http_get_json(
                self._endpoint,
                params={"q": query, "top_k": str(top_k)},
                headers=headers,
            )
        except Exception as exc:
            return f"Error: web_search failed: {exc}"

        items = self._extract_items(payload)
        if not items:
            return "No results"
        lines = [self._format_result(i + 1, item) for i, item in enumerate(items[:top_k])]
        return "\n".join(lines)

    async def _http_get_json(
        self, url: str, params: Dict[str, str], headers: Dict[str, str]
    ) -> Any:
        async with httpx.AsyncClient(
            timeout=self._timeout_seconds,
            follow_redirects=True,
        ) as client:
            response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response.json()

    def _extract_items(self, payload: Any) -> List[Any]:
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ("results", "items", "data"):
                value = payload.get(key)
                if isinstance(value, list):
                    return value
        return []

    def _format_result(self, index: int, item: Any) -> str:
        if isinstance(item, str):
            return f"{index}. {item}"
        if isinstance(item, dict):
            title = str(item.get("title") or item.get("name") or "Untitled")
            url = str(item.get("url") or item.get("link") or "")
            snippet = str(item.get("snippet") or item.get("description") or "")
            parts = [f"{index}. {title}"]
            if url:
                parts.append(url)
            if snippet:
                parts.append(snippet[:220])
            return " | ".join(parts)
        return f"{index}. {item}"


class WebFetchTool(Tool):
    name = "web_fetch"
    description = "Fetch webpage text content"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "url": {"type": "string"},
            "max_chars": {"type": "integer", "minimum": 200, "maximum": 20000},
        },
        "required": ["url"],
    }

    def __init__(
        self,
        enabled: bool = False,
        timeout_seconds: int = 15,
        user_agent: str = "FuanAgent/0.1",
    ) -> None:
        self._enabled = enabled
        self._timeout_seconds = timeout_seconds
        self._user_agent = user_agent

    async def execute(self, url: str, max_chars: int = 4000) -> str:
        if not self._enabled:
            return "Error: web_fetch is disabled"
        url_error = validate_public_http_url(url)
        if url_error:
            return f"Error: web_fetch blocked: {url_error}"
        try:
            text = await self._http_get_text(url)
        except Exception as exc:
            return f"Error: web_fetch failed: {exc}"
        compact = " ".join(text.split())
        return compact[:max_chars]

    async def _http_get_text(self, url: str) -> str:
        async with httpx.AsyncClient(
            timeout=self._timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": self._user_agent},
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.text
