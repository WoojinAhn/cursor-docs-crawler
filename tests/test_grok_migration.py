"""Regression coverage for the Grok Build documentation migration."""

from unittest.mock import MagicMock, patch

import pytest

from src.config import Config
from src.seed import seed_from_llms_txt
from src.url_manager import URLManager


INDEX = """# SpaceXSI Docs
- [Build](https://docs.grok.com/build.md)
- [Rules](https://docs.grok.com/build/agents-window/rules.md)
- [Help](https://docs.grok.com/build/agents-window/help.md)
- [Install](https://docs.grok.com/build/agents-window/help/getting-started/install.md)
- [API](https://docs.grok.com/developers/quickstart.md)
- [Adjacent](https://docs.grok.com/builder.md)
"""


@pytest.mark.parametrize("scope, expected", [
    ("docs", {"https://docs.grok.com/build",
              "https://docs.grok.com/build/agents-window/rules"}),
    ("help", {"https://docs.grok.com/build/agents-window/help",
              "https://docs.grok.com/build/agents-window/help/getting-started/install"}),
])
def test_migrated_index_seeds_separate_scopes(scope, expected):
    config = Config(SCOPE=scope)
    manager = URLManager(config.scope_base_url,
                         allowed_path_prefixes=config.scope_prefixes)
    response = MagicMock()
    response.__enter__.return_value = response
    response.read.return_value = INDEX.encode()
    with patch("src.seed.urlopen", return_value=response):
        urls = seed_from_llms_txt(manager, config.LLMS_TXT_URL,
                                  config.scope_seed_regex)
    assert urls == expected
    assert manager._queued_urls == expected


def test_markdown_link_does_not_create_duplicate_page():
    manager = URLManager("https://docs.grok.com/build",
                         allowed_path_prefixes=["/build/"])
    assert manager.add_url("/build/agents-window/rules")
    assert not manager.add_url("/build/agents-window/rules.md")
    assert not manager.add_url("/build.md")


@pytest.mark.parametrize("scope, accepted, rejected", [
    ("docs", "/build/agents-window/rules",
     "/build/agents-window/help/getting-started/install"),
    ("help", "/build/agents-window/help/getting-started/install",
     "/build/agents-window/rules"),
])
def test_discovered_links_stay_in_scope(scope, accepted, rejected):
    config = Config(SCOPE=scope)
    manager = URLManager(
        config.scope_base_url, allowed_path_prefixes=config.scope_prefixes,
        excluded_path_prefixes=config.scope_excluded_prefixes,
    )
    assert manager.add_url(accepted)
    assert not manager.add_url(rejected)
    assert not manager.add_url(rejected + ".md")
    assert not manager.add_url("https://cursor.com/docs/rules")
    assert not manager.add_url("/developers/quickstart")
    assert not manager.add_url("/builder")
    if scope == "docs":
        assert not manager.add_url("/build/agents-window/help")
        assert not manager.add_url("/build/agents-window/help.md")
