"""Client for Exa's hosted MCP server (https://mcp.exa.ai/mcp).

Works without an API key (web search and page fetch, at Exa's free rate limit).
Set ``EXA_API_KEY`` (environment or a ``.env`` file) for higher limits and to
enable the Exa Agent tools.
"""

from __future__ import annotations

import asyncio
import json
import os
from contextlib import AsyncExitStack
from typing import Any

import httpx2
from dotenv import find_dotenv, load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_URL = "https://mcp.exa.ai/mcp"
BASE_TOOLS = ["web_search_exa", "web_fetch_exa", "web_search_advanced_exa"]
AGENT_TOOLS = "agent_tools"  # Exa's name for agent_run + agent_run_status in the ?tools= list


class ExaMCPError(RuntimeError):
    """An Exa MCP tool call returned an error."""


class MissingAPIKeyError(ExaMCPError):
    """A tool that needs an API key was called without one."""


def get_api_key() -> str | None:
    """Return ``EXA_API_KEY`` from the environment or a ``.env`` in the current directory."""
    load_dotenv(find_dotenv(usecwd=True))
    return os.getenv("EXA_API_KEY") or None


def _drop_none(args: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in args.items() if v is not None and v is not False}


class ExaMCP:
    """Async session with Exa's MCP server. Use as ``async with ExaMCP() as exa: ...``."""

    def __init__(self, api_key: str | None = None, url: str = MCP_URL) -> None:
        self.api_key = api_key if api_key is not None else get_api_key()
        self.url = url
        self._stack: AsyncExitStack | None = None
        self.session: ClientSession | None = None

    @property
    def endpoint(self) -> str:
        tools = BASE_TOOLS + ([AGENT_TOOLS] if self.api_key else [])
        return f"{self.url}?tools={','.join(tools)}"

    async def __aenter__(self) -> ExaMCP:
        self._stack = AsyncExitStack()
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        http = await self._stack.enter_async_context(
            httpx2.AsyncClient(headers=headers, timeout=httpx2.Timeout(30.0, read=300.0))
        )
        read, write = await self._stack.enter_async_context(
            streamable_http_client(self.endpoint, http_client=http)
        )
        self.session = await self._stack.enter_async_context(ClientSession(read, write))
        await self.session.initialize()
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._stack:
            await self._stack.aclose()
        self._stack = self.session = None

    async def list_tools(self) -> list[str]:
        assert self.session, "use ExaMCP as an async context manager"
        return [t.name for t in (await self.session.list_tools()).tools]

    async def call(self, tool: str, arguments: dict[str, Any]) -> str:
        """Call an Exa MCP tool and return its text output."""
        assert self.session, "use ExaMCP as an async context manager"
        result = await self.session.call_tool(tool, arguments)
        text = "\n".join(c.text for c in result.content if getattr(c, "type", None) == "text")
        if result.is_error:
            raise ExaMCPError(f"{tool} failed: {text or 'no details returned'}")
        return text

    async def search(self, query: str, *, objective: str | None = None, num_results: int = 10) -> str:
        """Web search; returns markdown with titles, URLs and highlights."""
        return await self.call("web_search_exa", {
            "query": query,
            "objective": objective or f"Find the most relevant, authoritative pages for: {query}",
            "numResults": num_results,
        })

    async def advanced_search(
        self,
        query: str,
        *,
        num_results: int = 10,
        type: str | None = None,
        category: str | None = None,
        include_domains: list[str] | None = None,
        exclude_domains: list[str] | None = None,
        start_published_date: str | None = None,
        end_published_date: str | None = None,
        text_max_characters: int | None = None,
        highlights: bool = False,
        summary: bool = False,
        summary_query: str | None = None,
        **extra: Any,
    ) -> dict[str, Any]:
        """Filtered search; returns the parsed JSON response (``results``, ``requestId``, ...).

        ``extra`` is passed through as-is, using the server's camelCase names
        (e.g. ``userLocation="US"``, ``maxAgeHours=0``, ``subpages=2``).
        """
        args = _drop_none({
            "query": query,
            "numResults": num_results,
            "type": type,
            "category": category,
            "includeDomains": include_domains,
            "excludeDomains": exclude_domains,
            "startPublishedDate": start_published_date,
            "endPublishedDate": end_published_date,
            "textMaxCharacters": text_max_characters,
            "enableHighlights": highlights,
            "enableSummary": summary,
            "summaryQuery": summary_query,
            **extra,
        })
        text = await self.call("web_search_advanced_exa", args)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ExaMCPError(f"unexpected non-JSON response: {text[:300]}") from e

    async def fetch(self, urls: str | list[str], *, max_characters: int | None = None) -> str:
        """Read one or more pages as clean markdown."""
        urls = [urls] if isinstance(urls, str) else list(urls)
        return await self.call("web_fetch_exa", _drop_none({"urls": urls, "maxCharacters": max_characters}))

    def _require_key(self) -> None:
        if not self.api_key:
            raise MissingAPIKeyError(
                "Exa Agent needs an API key. Set EXA_API_KEY in your environment or a .env file "
                "(get one at https://dashboard.exa.ai/api-keys)."
            )

    async def agent_run(
        self, query: str, *, effort: str | None = None, output_schema: dict[str, Any] | None = None,
        **extra: Any,
    ) -> str:
        """Start a (billable) Exa Agent research run. Returns the result, or a run ID if still running."""
        self._require_key()
        return await self.call("agent_run", _drop_none(
            {"query": query, "effort": effort, "outputSchema": output_schema, **extra}))

    async def agent_run_status(self, run_id: str) -> str:
        """Check an Exa Agent run and return its status or result."""
        self._require_key()
        return await self.call("agent_run_status", {"runId": run_id})


# --- Synchronous convenience functions (one MCP session per call) ---------------------------

def _run(method: str, *args: Any, api_key: str | None = None, **kwargs: Any) -> Any:
    async def go() -> Any:
        async with ExaMCP(api_key=api_key) as exa:
            return await getattr(exa, method)(*args, **kwargs)
    return asyncio.run(go())


def search(query: str, **kwargs: Any) -> str:
    return _run("search", query, **kwargs)


def advanced_search(query: str, **kwargs: Any) -> dict[str, Any]:
    return _run("advanced_search", query, **kwargs)


def fetch(urls: str | list[str], **kwargs: Any) -> str:
    return _run("fetch", urls, **kwargs)


def agent_run(query: str, **kwargs: Any) -> str:
    return _run("agent_run", query, **kwargs)


def agent_run_status(run_id: str, **kwargs: Any) -> str:
    return _run("agent_run_status", run_id, **kwargs)
