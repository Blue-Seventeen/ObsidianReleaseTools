from __future__ import annotations

import re


WIKILINK_ATTACHMENT_PATTERN = re.compile(r"!\[\[([^\]]+)\]\]")
MARKDOWN_ATTACHMENT_PATTERN = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")


def extract_attachments(markdown: str) -> tuple[str, ...]:
    seen: dict[str, None] = {}

    for match in WIKILINK_ATTACHMENT_PATTERN.finditer(markdown):
        seen.setdefault(match.group(1).strip(), None)

    for match in MARKDOWN_ATTACHMENT_PATTERN.finditer(markdown):
        seen.setdefault(match.group(1).strip(), None)

    return tuple(seen.keys())
