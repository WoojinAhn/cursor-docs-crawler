"""Scope the shared Grok index to Build while reading old Cursor snapshots."""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "documentation_index.py"


def _index(tmp_path, content, output_format="urls"):
    source = tmp_path / "llms.txt"
    source.write_text(content, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--format", output_format, str(source)],
        capture_output=True,
        text=True,
    )


def test_current_and_legacy_urls_are_deduplicated_and_scoped(tmp_path):
    result = _index(tmp_path, """# Docs
- [Build](https://docs.grok.com/build.md)
- [Build again](https://docs.grok.com/build.md)
- [Agent](https://docs.grok.com/build/agents-window/agent/overview.md)
- [Help](https://docs.grok.com/build/agents-window/help/install.md)
- [Old docs](https://cursor.com/docs/agent/overview.md)
- [Old help](https://cursor.com/help/install.md)
- [API](https://docs.grok.com/developers/quickstart.md)
- [Near match](https://docs.grok.com/builder/example.md)
- [Other host](https://docs.grok.com.example/build.md)
- [Other Cursor page](https://cursor.com/changelog.md)
""")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "https://cursor.com/docs/agent/overview",
        "https://cursor.com/help/install",
        "https://docs.grok.com/build",
        "https://docs.grok.com/build/agents-window/agent/overview",
        "https://docs.grok.com/build/agents-window/help/install",
    ]


def test_empty_url_selection_succeeds_for_release_comparison(tmp_path):
    result = _index(tmp_path, "# API\n- https://docs.grok.com/developers/text.md\n")
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_snapshot_ignores_unrelated_changes_but_preserves_languages(tmp_path):
    shared = """Available languages: en
- [Build](https://docs.grok.com/build.md)
- [Help](https://docs.grok.com/build/agents-window/help.md)
"""
    old = _index(tmp_path, "# API v1\n" + shared, "markdown")
    new = _index(
        tmp_path,
        "# API v2\n- [New API](https://docs.grok.com/developers/new.md)\n" + shared,
        "markdown",
    )
    assert old.returncode == new.returncode == 0
    assert old.stdout == new.stdout
    assert "Available languages: en" in new.stdout
    assert "https://docs.grok.com/build.md" in new.stdout
    assert "developers" not in new.stdout


def test_empty_snapshot_is_rejected_before_overwriting_fallback(tmp_path):
    result = _index(tmp_path, "# API\n", "markdown")
    assert result.returncode != 0
    assert "No documentation URLs" in result.stderr
