"""Thin convenience layer over the official ``exa-py`` SDK.

Reads ``EXA_API_KEY`` from the environment (or a local ``.env`` file) and
exposes the main Exa endpoints with sensible defaults.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from dotenv import find_dotenv, load_dotenv
from exa_py import Exa
from exa_py.api import AnswerResponse, SearchResponse


class MissingAPIKeyError(RuntimeError):
    """Raised when no Exa API key can be found."""


@lru_cache(maxsize=1)
def get_client(api_key: str | None = None) -> Exa:
    """Return a cached Exa client, loading ``EXA_API_KEY`` from env/.env if needed."""
    load_dotenv(find_dotenv(usecwd=True))
    key = api_key or os.getenv("EXA_API_KEY")
    if not key:
        raise MissingAPIKeyError(
            "No Exa API key found. Set EXA_API_KEY in your environment or in a .env file "
            "(get a key at https://dashboard.exa.ai/api-keys)."
        )
    return Exa(api_key=key)


def _contents(text: bool | int, highlights: bool, summary: bool) -> dict[str, Any] | None:
    """Build an Exa ``contents`` options dict. ``text`` may be a max character count."""
    opts: dict[str, Any] = {}
    if text:
        opts["text"] = {"max_characters": text} if isinstance(text, int) and text is not True else True
    if highlights:
        opts["highlights"] = True
    if summary:
        opts["summary"] = True
    return opts or None


def search(
    query: str,
    *,
    num_results: int = 10,
    type: str = "auto",
    category: str | None = None,
    include_domains: list[str] | None = None,
    exclude_domains: list[str] | None = None,
    start_published_date: str | None = None,
    end_published_date: str | None = None,
    text: bool | int = False,
    highlights: bool = False,
    summary: bool = False,
    client: Exa | None = None,
) -> SearchResponse:
    """Run an Exa web search, optionally fetching page contents in the same call."""
    exa = client or get_client()
    return exa.search(
        query,
        num_results=num_results,
        type=type,
        category=category,
        include_domains=include_domains,
        exclude_domains=exclude_domains,
        start_published_date=start_published_date,
        end_published_date=end_published_date,
        contents=_contents(text, highlights, summary) or False,
    )


def find_similar(
    url: str,
    *,
    num_results: int = 10,
    exclude_source_domain: bool = True,
    text: bool | int = False,
    highlights: bool = False,
    summary: bool = False,
    client: Exa | None = None,
) -> SearchResponse:
    """Find pages similar to ``url``."""
    exa = client or get_client()
    return exa.find_similar(
        url,
        num_results=num_results,
        exclude_source_domain=exclude_source_domain,
        contents=_contents(text, highlights, summary) or False,
    )


def get_contents(
    urls: str | list[str],
    *,
    text: bool | int = True,
    highlights: bool = False,
    summary: bool = False,
    client: Exa | None = None,
) -> SearchResponse:
    """Fetch clean page contents for one or more URLs."""
    exa = client or get_client()
    return exa.get_contents(urls, **(_contents(text, highlights, summary) or {"text": True}))


def answer(query: str, *, include_text: bool = False, client: Exa | None = None) -> AnswerResponse:
    """Get an LLM-generated answer to ``query``, grounded in cited web results."""
    exa = client or get_client()
    return exa.answer(query, text=include_text)
