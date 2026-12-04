# exa-project

A Python client and CLI for [Exa](https://exa.ai), built on Exa's hosted
[MCP server](https://exa.ai/docs/get-started/exa-mcp) (`https://mcp.exa.ai/mcp`)
and the official [`mcp`](https://pypi.org/project/mcp/) Python SDK.

## Setup

```bash
uv sync
```

**No API key is needed** for search and page fetching: they run at Exa's free rate limit.
For higher limits and for Exa Agent (multi-step research), add a key from
<https://dashboard.exa.ai/api-keys>:

```bash
cp .env.example .env   # then set EXA_API_KEY
```

The key is read from the `EXA_API_KEY` environment variable or a `.env` file in the current
directory, and sent to the server in the `x-api-key` header.

## CLI

```bash
uv run exa search "blog posts comparing Python web frameworks" -n 5
uv run exa advanced "AI startups" --category company --since 2026-01-01 --summary
uv run exa advanced "vector database" --include-domain github.com --highlights --json
uv run exa fetch https://exa.ai --max-chars 2000
uv run exa tools                                    # tools available to you
uv run exa agent "List 10 European climate-tech startups founded since 2023" --effort low   # key, billable
uv run exa status agent_run_...                     # check a running agent job
```

| Command    | MCP tool                  | Output                     |
|------------|---------------------------|----------------------------|
| `search`   | `web_search_exa`          | Markdown                   |
| `advanced` | `web_search_advanced_exa` | Structured JSON (filters)  |
| `fetch`    | `web_fetch_exa`           | Markdown page content      |
| `agent`    | `agent_run`               | Result or run ID (API key) |
| `status`   | `agent_run_status`        | Run status/result (API key)|

## Library

```python
from exa_project import search, advanced_search, fetch

print(search("best practices for Python packaging in 2026", num_results=3))

resp = advanced_search("open-source vector databases", include_domains=["github.com"], highlights=True)
for r in resp["results"]:
    print(r["title"], r["url"])
```

Each of those functions opens its own MCP session. To make several calls over one session,
use the async client:

```python
import asyncio
from exa_project import ExaMCP

async def main():
    async with ExaMCP() as exa:
        resp = await exa.advanced_search("rust async runtimes", num_results=3)
        print(await exa.fetch([r["url"] for r in resp["results"]], max_characters=1000))

asyncio.run(main())
```

`advanced_search` passes any extra keyword arguments to the server unchanged, using its
camelCase parameter names (for example `userLocation="US"`, `maxAgeHours=0`, `subpages=2`).
`uv run exa tools` and the Exa docs list what the server accepts.

## Tests

```bash
uv run pytest
```

Tests replace the MCP session with a stand-in, so they need no API key or network access.
