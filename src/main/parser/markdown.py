from __future__ import annotations

import re


TITLE_PATTERN = re.compile(r"(?m)^\s*#\s+(.+?)\s*$")
TAG_PATTERN = re.compile(r"(?<![\w/])#([A-Za-z0-9][\w/-]*)")


def extract_title(markdown: str, fallback: str | None = None) -> str:
    match = TITLE_PATTERN.search(markdown)
    if match:
        return match.group(1).strip()

    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped

    return fallback or ""


def extract_tags(markdown: str) -> tuple[str, ...]:
    seen: dict[str, None] = {}
    for match in TAG_PATTERN.finditer(markdown):
        seen.setdefault(match.group(1), None)
    return tuple(seen.keys())
