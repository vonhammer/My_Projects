"""Command-line interface: ``exa search|similar|contents|answer``."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, is_dataclass
from typing import Any

from exa_project import client as exa


def _to_jsonable(obj: Any) -> Any:
    if is_dataclass(obj):
        return {k: _to_jsonable(v) for k, v in asdict(obj).items() if v is not None}
    if isinstance(obj, list):
        return [_to_jsonable(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _to_jsonable(v) for k, v in obj.items()}
    return obj


def _print_results(response: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(_to_jsonable(response), indent=2, default=str))
        return
    for i, r in enumerate(response.results, 1):
        print(f"{i}. {r.title or '(untitled)'}\n   {r.url}")
        if r.published_date:
            print(f"   published: {r.published_date[:10]}")
        if getattr(r, "summary", None):
            print(f"   summary: {r.summary}")
        for h in getattr(r, "highlights", None) or []:
            print(f"   > {h.strip()}")
        if getattr(r, "text", None):
            snippet = r.text.strip().replace("\n", " ")
            print(f"   {snippet[:300]}{'…' if len(snippet) > 300 else ''}")
        print()


def _add_content_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--text", type=int, nargs="?", const=True, default=False, metavar="MAX_CHARS",
                   help="include page text (optionally capped at MAX_CHARS)")
    p.add_argument("--highlights", action="store_true", help="include relevant highlights")
    p.add_argument("--summary", action="store_true", help="include an AI summary per result")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="exa", description="Query the Exa API.")
    parser.add_argument("--json", action="store_true", help="print raw JSON output")
    sub = parser.add_subparsers(dest="command", required=True)

    s = sub.add_parser("search", help="search the web")
    s.add_argument("query")
    s.add_argument("-n", "--num-results", type=int, default=10)
    s.add_argument("--type", default="auto", help="auto | fast | neural | keyword | deep")
    s.add_argument("--category", help="e.g. company, research paper, news, pdf, github, personal site")
    s.add_argument("--include-domain", action="append", dest="include_domains")
    s.add_argument("--exclude-domain", action="append", dest="exclude_domains")
    s.add_argument("--since", dest="start_published_date", help="ISO date, e.g. 2026-01-01")
    s.add_argument("--until", dest="end_published_date", help="ISO date")
    _add_content_flags(s)

    sim = sub.add_parser("similar", help="find pages similar to a URL")
    sim.add_argument("url")
    sim.add_argument("-n", "--num-results", type=int, default=10)
    _add_content_flags(sim)

    c = sub.add_parser("contents", help="fetch page contents for URLs")
    c.add_argument("urls", nargs="+")
    _add_content_flags(c)

    a = sub.add_parser("answer", help="get a cited answer to a question")
    a.add_argument("query")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "search":
            resp = exa.search(
                args.query, num_results=args.num_results, type=args.type, category=args.category,
                include_domains=args.include_domains, exclude_domains=args.exclude_domains,
                start_published_date=args.start_published_date, end_published_date=args.end_published_date,
                text=args.text, highlights=args.highlights, summary=args.summary,
            )
            _print_results(resp, args.json)
        elif args.command == "similar":
            resp = exa.find_similar(args.url, num_results=args.num_results,
                                    text=args.text, highlights=args.highlights, summary=args.summary)
            _print_results(resp, args.json)
        elif args.command == "contents":
            resp = exa.get_contents(args.urls, text=args.text or True,
                                    highlights=args.highlights, summary=args.summary)
            _print_results(resp, args.json)
        elif args.command == "answer":
            resp = exa.answer(args.query)
            if args.json:
                print(json.dumps(_to_jsonable(resp), indent=2, default=str))
            else:
                print(resp.answer, "\n\nSources:")
                for c in resp.citations:
                    print(f"  - {c.title or c.url}: {c.url}")
    except exa.MissingAPIKeyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
