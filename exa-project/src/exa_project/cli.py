"""Command-line interface: ``exa search|advanced|fetch|agent|status|tools``."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from exa_project.client import ExaMCP, ExaMCPError


def _print_advanced(resp: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(resp, indent=2))
        return
    for i, r in enumerate(resp.get("results", []), 1):
        print(f"{i}. {r.get('title') or '(untitled)'}\n   {r.get('url')}")
        if r.get("publishedDate"):
            print(f"   published: {r['publishedDate'][:10]}")
        if r.get("summary"):
            print(f"   summary: {r['summary']}")
        for h in r.get("highlights") or []:
            print(f"   > {h.strip()[:300]}")
        if r.get("text"):
            snippet = r["text"].strip().replace("\n", " ")
            print(f"   {snippet[:300]}{'…' if len(snippet) > 300 else ''}")
        print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="exa", description="Query Exa through its hosted MCP server.")
    sub = parser.add_subparsers(dest="command", required=True)

    s = sub.add_parser("search", help="web search (markdown results)")
    s.add_argument("query")
    s.add_argument("-n", "--num-results", type=int, default=10)
    s.add_argument("--objective", help="what the results should cover or rank first")

    a = sub.add_parser("advanced", help="web search with filters (structured results)")
    a.add_argument("query")
    a.add_argument("-n", "--num-results", type=int, default=10)
    a.add_argument("--type", choices=["auto", "lite"], help="search type (default: auto)")
    a.add_argument("--category", choices=["company", "publication", "news", "pdf", "github",
                                          "personal site", "people", "financial report"])
    a.add_argument("--include-domain", action="append", dest="include_domains")
    a.add_argument("--exclude-domain", action="append", dest="exclude_domains")
    a.add_argument("--since", dest="start_published_date", help="ISO date, e.g. 2026-01-01")
    a.add_argument("--until", dest="end_published_date", help="ISO date")
    a.add_argument("--text", type=int, dest="text_max_characters", metavar="MAX_CHARS",
                   help="include up to MAX_CHARS of page text")
    a.add_argument("--highlights", action="store_true")
    a.add_argument("--summary", action="store_true")
    a.add_argument("--json", action="store_true", help="print the raw JSON response")

    f = sub.add_parser("fetch", help="read pages as markdown")
    f.add_argument("urls", nargs="+")
    f.add_argument("--max-chars", type=int, dest="max_characters")

    ag = sub.add_parser("agent", help="start an Exa Agent research run (needs API key; billable)")
    ag.add_argument("query")
    ag.add_argument("--effort", choices=["minimal", "low", "medium", "high", "xhigh", "ultra", "auto"])

    st = sub.add_parser("status", help="check an Exa Agent run (needs API key)")
    st.add_argument("run_id")

    sub.add_parser("tools", help="list the tools the MCP server offers you")
    return parser


async def _dispatch(args: argparse.Namespace) -> None:
    async with ExaMCP() as exa:
        if args.command == "search":
            print(await exa.search(args.query, objective=args.objective, num_results=args.num_results))
        elif args.command == "advanced":
            resp = await exa.advanced_search(
                args.query, num_results=args.num_results, type=args.type, category=args.category,
                include_domains=args.include_domains, exclude_domains=args.exclude_domains,
                start_published_date=args.start_published_date,
                end_published_date=args.end_published_date,
                text_max_characters=args.text_max_characters,
                highlights=args.highlights, summary=args.summary,
            )
            _print_advanced(resp, args.json)
        elif args.command == "fetch":
            print(await exa.fetch(args.urls, max_characters=args.max_characters))
        elif args.command == "agent":
            print(await exa.agent_run(args.query, effort=args.effort))
        elif args.command == "status":
            print(await exa.agent_run_status(args.run_id))
        elif args.command == "tools":
            print("\n".join(await exa.list_tools()))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        asyncio.run(_dispatch(args))
    except ExaMCPError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
