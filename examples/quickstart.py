"""Minimal end-to-end example. Run with: uv run python examples/quickstart.py"""

from exa_project import answer, search

results = search("best open-source vector databases", num_results=5, highlights=True)
for r in results.results:
    print(r.title, "-", r.url)

resp = answer("What is Exa.ai?")
print("\n", resp.answer)
