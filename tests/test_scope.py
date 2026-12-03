import re

import pytest
from src.config import Config, TestConfig
from src.pdf_generator import PDFGenerator
from src.models import PageContent


class TestScopeConfig:
    def test_default_scope_is_docs(self):
        config = Config()
        assert config.SCOPE == "docs"

    def test_docs_scope_prefixes(self):
        config = Config()
        config.SCOPE = "docs"
        assert config.scope_prefixes == ["/build/"]

    def test_help_scope_prefixes(self):
        config = Config()
        config.SCOPE = "help"
        assert config.scope_prefixes == ["/build/agents-window/help/"]

    def test_docs_scope_seed_regex(self):
        config = Config()
        config.SCOPE = "docs"
        assert "/build" in config.scope_seed_regex

    def test_help_scope_seed_regex(self):
        config = Config()
        config.SCOPE = "help"
        assert "/help" in config.scope_seed_regex

    def test_docs_scope_output_file(self):
        config = Config()
        config.SCOPE = "docs"
        assert config.scope_output_file == "cursor_docs.pdf"

    def test_help_scope_output_file(self):
        config = Config()
        config.SCOPE = "help"
        assert config.scope_output_file == "cursor_help.pdf"

    def test_docs_scope_base_url(self):
        config = Config()
        config.SCOPE = "docs"
        assert config.scope_base_url == "https://docs.grok.com/build"

    def test_help_scope_base_url(self):
        config = Config()
        config.SCOPE = "help"
        assert config.scope_base_url == "https://docs.grok.com/build/agents-window/help"

    def test_invalid_scope_raises(self):
        config = Config()
        config.SCOPE = "invalid"
        with pytest.raises(ValueError):
            _ = config.scope_prefixes


SAMPLE_LLMS_TXT = """
# Cursor Docs
- [Docs](https://docs.grok.com/build.md)
- [Agent](https://docs.grok.com/build/agent/overview.md)
- [Rules](https://docs.grok.com/build/rules.md)
# Help
- [Install](https://docs.grok.com/build/agents-window/help/getting-started/install.md)
- [Agent Issues](https://docs.grok.com/build/agents-window/help/troubleshooting/agent-issues.md)
# Other
- [Changelog](https://cursor.com/changelog.md)
"""


class TestSeedRegex:
    def test_docs_regex_matches_only_docs(self):
        config = Config()
        config.SCOPE = "docs"
        matches = re.findall(config.scope_seed_regex, SAMPLE_LLMS_TXT)
        urls = [u.removesuffix(".md") for u in matches]
        assert "https://docs.grok.com/build" in urls
        assert "https://docs.grok.com/build/agent/overview" in urls
        assert all("/help/" not in u for u in urls)

    def test_help_regex_matches_only_help(self):
        config = Config()
        config.SCOPE = "help"
        matches = re.findall(config.scope_seed_regex, SAMPLE_LLMS_TXT)
        urls = [u.removesuffix(".md") for u in matches]
        assert "https://docs.grok.com/build/agents-window/help/getting-started/install" in urls
        assert all("/docs/" not in u for u in urls)


class TestHelpTestConfig:
    def test_help_scope_test_urls(self):
        config = TestConfig()
        config.SCOPE = "help"
        urls = config.active_test_urls
        assert len(urls) == 10
        assert all("docs.grok.com/build/agents-window/help/" in u for u in urls)

    def test_docs_scope_test_urls_unchanged(self):
        config = TestConfig()
        config.SCOPE = "docs"
        urls = config.active_test_urls
        assert len(urls) == 10
        assert all("docs.grok.com/build" in u for u in urls)

    def test_stale_urls_fixed(self):
        config = TestConfig()
        # These old URLs should no longer be in the defaults
        for url in config.TEST_URLS:
            assert "get-started/concepts" not in url
            assert url != "https://docs.grok.com/build/models"
            assert "context/rules" not in url


class TestPDFScopeTitle:
    def test_docs_scope_title(self):
        config = Config()
        config.SCOPE = "docs"
        gen = PDFGenerator(config)
        pages = [PageContent(
            url="https://docs.grok.com/build/test",
            title="Test",
            content_html="<p>test</p>",
            text_content="test",
        )]
        html = gen._create_html_document(pages)
        assert "Grok Build Documentation" in html
        assert "Technical Reference" in html

    def test_help_scope_title(self):
        config = Config()
        config.SCOPE = "help"
        gen = PDFGenerator(config)
        pages = [PageContent(
            url="https://docs.grok.com/build/agents-window/help/test",
            title="Test",
            content_html="<p>test</p>",
            text_content="test",
        )]
        html = gen._create_html_document(pages)
        assert "Grok Build Help Center" in html
        assert "User Guide" in html
