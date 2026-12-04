from unittest.mock import MagicMock

import pytest

from exa_project import client
from exa_project.cli import main


def test_contents_options():
    assert client._contents(False, False, False) is None
    assert client._contents(True, True, False) == {"text": True, "highlights": True}
    assert client._contents(500, False, True) == {"text": {"max_characters": 500}, "summary": True}


def test_search_passes_options_to_sdk():
    fake = MagicMock()
    client.search("llms", num_results=3, text=200, include_domains=["arxiv.org"], client=fake)
    _, kwargs = fake.search.call_args
    assert fake.search.call_args.args == ("llms",)
    assert kwargs["num_results"] == 3
    assert kwargs["include_domains"] == ["arxiv.org"]
    assert kwargs["contents"] == {"text": {"max_characters": 200}}


def test_search_without_contents_disables_them():
    fake = MagicMock()
    client.search("q", client=fake)
    assert fake.search.call_args.kwargs["contents"] is False


def test_missing_api_key(monkeypatch, tmp_path):
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)  # make sure no .env is picked up
    client.get_client.cache_clear()
    with pytest.raises(client.MissingAPIKeyError):
        client.get_client()
    assert main(["search", "anything"]) == 2
    client.get_client.cache_clear()
