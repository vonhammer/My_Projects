"""Minimal end-to-end example. Run with: uv run python examples/quickstart.py"""

import asyncio

from exa_project import ExaMCP


async def main() -> None:
    async with ExaMCP() as exa:  # one session, several calls
        resp = await exa.advanced_search("open-source vector databases", num_results=5,
                                         include_domains=["github.com"])
        for r in resp["results"]:
            print(r["title"], "-", r["url"])

        print(await exa.fetch(resp["results"][0]["url"], max_characters=1000))


asyncio.run(main())
