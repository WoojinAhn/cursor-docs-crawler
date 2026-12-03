#!/usr/bin/env python3
"""Select Grok Build documentation and legacy Cursor docs/help from llms.txt."""

import argparse
import re
import sys
from urllib.parse import urlsplit


URL_PATTERN = re.compile(r"https://[^\s)<>]+\.md(?=[\s)<>]|$)")
ROOTS = {
    "docs.grok.com": ("/build",),
    "cursor.com": ("/docs", "/help"),
}


def documentation_entries(text):
    entries = {}
    for line in text.splitlines():
        for url in URL_PATTERN.findall(line):
            parsed = urlsplit(url)
            path = parsed.path.removesuffix(".md")
            if any(
                path == root or path.startswith(root + "/")
                for root in ROOTS.get(parsed.netloc, ())
            ):
                entries.setdefault(url.removesuffix(".md"), line.strip())
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=argparse.FileType("r", encoding="utf-8"), default=sys.stdin)
    parser.add_argument("--format", choices=("urls", "markdown"), default="urls")
    args = parser.parse_args()
    text = args.source.read()
    entries = documentation_entries(text)

    if args.format == "urls":
        for url in sorted(entries):
            print(url)
        return

    if not entries:
        parser.exit(1, "No documentation URLs found; refusing to replace the snapshot.\n")

    print("# Grok Build Documentation\n")
    for line in text.splitlines():
        if line.startswith("Available languages:"):
            print(line + "\n")
            break
    for url in sorted(entries):
        print(entries[url])


if __name__ == "__main__":
    main()
