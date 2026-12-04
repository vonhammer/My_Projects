import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from exa_project import client
from exa_project.client import ExaMCP, ExaMCPError, MissingAPIKeyError


def _text_result(text: str, is_error: bool = False):
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)], is_error=is_error)


def _exa(api_key=None, result=None):
    exa = ExaMCP(api_key=api_key or "")
    exa.session = AsyncMock()
    exa.session.call_tool.return_value = result or _text_result("ok")
    return exa


def test_endpoint_adds_agent_tools_only_with_key():
    assert "agent_tools" not in ExaMCP(api_key="").endpoint
    assert ExaMCP(api_key="k").endpoint.endswith("web_search_advanced_exa,agent_tools")


def test_search_sends_required_objective():
    exa = _exa()
    asyncio.run(exa.search("rust web frameworks", num_results=3))
    tool, args = exa.session.call_tool.call_args.args
    assert tool == "web_search_exa"
    assert args["query"] == "rust web frameworks" and args["numResults"] == 3 and args["objective"]


def test_advanced_search_maps_names_and_parses_json():
    exa = _exa(result=_text_result('{"results": [{"url": "https://a.dev"}]}'))
    resp = asyncio.run(exa.advanced_search(
        "q", include_domains=["github.com"], highlights=True, summary=False, maxAgeHours=0))
    tool, args = exa.session.call_tool.call_args.args
    assert tool == "web_search_advanced_exa"
    assert args == {"query": "q", "numResults": 10, "includeDomains": ["github.com"],
                    "enableHighlights": True, "maxAgeHours": 0}
    assert resp["results"][0]["url"] == "https://a.dev"


def test_fetch_wraps_single_url():
    exa = _exa()
    asyncio.run(exa.fetch("https://exa.ai"))
    assert exa.session.call_tool.call_args.args == ("web_fetch_exa", {"urls": ["https://exa.ai"]})


def test_tool_error_raises():
    exa = _exa(result=_text_result("rate limited", is_error=True))
    with pytest.raises(ExaMCPError, match="rate limited"):
        asyncio.run(exa.search("x"))


def test_agent_requires_api_key():
    exa = _exa()
    with pytest.raises(MissingAPIKeyError):
        asyncio.run(exa.agent_run("research"))
    exa.session.call_tool.assert_not_called()


def test_api_key_from_env(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("EXA_API_KEY", "abc")
    assert client.get_api_key() == "abc"
    monkeypatch.delenv("EXA_API_KEY")
    assert client.get_api_key() is None
