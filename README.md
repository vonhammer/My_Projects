# exa-project

A Python client and CLI for the [Exa](https://exa.ai) search API, built on the official
[`exa-py`](https://pypi.org/project/exa-py/) SDK.

## Setup

```bash
uv sync
cp .env.example .env   # then add your EXA_API_KEY
```

Get an API key at <https://dashboard.exa.ai/api-keys>. The key is read from the
`EXA_API_KEY` environment variable or from a `.env` file in the current directory.

## CLI

```bash
uv run exa search "latest research on retrieval augmented generation" -n 5 --highlights
uv run exa search "AI startups" --category company --since 2026-01-01 --summary
uv run exa similar https://exa.ai -n 5
uv run exa contents https://example.com --text 2000
uv run exa answer "What is the tallest building in the world?"
uv run exa --json search "python packaging"      # raw JSON output
```

## Library

```python
from exa_project import search, find_similar, get_contents, answer

resp = search("open-source vector databases", num_results=5, text=1000)
for r in resp.results:
    print(r.title, r.url)

print(answer("What is Exa?").answer)
```

For anything not wrapped here (websets, research, monitors, streaming), use the SDK
client directly: `from exa_project import get_client; exa = get_client()`.

## Tests

```bash
uv run pytest
```

Tests mock the SDK, so they need no API key or network access.
