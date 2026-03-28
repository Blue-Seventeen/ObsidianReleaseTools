from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Iterable

from src.main.parser.metadata import MetadataBlock


METADATA_BLOCK_PATTERN = re.compile(
    r"(?ms)^%%(?P<marker>[^\r\n%]+)[ \t]*\r?\n(?P<body>.*?)\r?\n%%[ \t]*"
)


@dataclass
class MetadataBlockMatch:
    block: MetadataBlock
    start: int
    end: int
    raw_body: str


def find_metadata_block(
    markdown: str,
    marker_names: Iterable[str] | None = None,
) -> MetadataBlockMatch | None:
    allowed_markers = {item.strip() for item in marker_names} if marker_names else None

    for match in METADATA_BLOCK_PATTERN.finditer(markdown):
        marker_name = match.group("marker").strip()
        if allowed_markers is not None and marker_name not in allowed_markers:
            continue

        raw_body = match.group("body").strip()
        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid metadata block JSON for marker {marker_name}") from exc

        if not isinstance(payload, dict):
            raise ValueError("Metadata block JSON must be an object")

        return MetadataBlockMatch(
            block=MetadataBlock.from_payload(payload, marker_name=marker_name),
            start=match.start(),
            end=match.end(),
            raw_body=raw_body,
        )

    return None


def parse_metadata_block(
    markdown: str,
    marker_names: Iterable[str] | None = None,
) -> MetadataBlock | None:
    match = find_metadata_block(markdown, marker_names=marker_names)
    return None if match is None else match.block


def render_metadata_block(block: MetadataBlock) -> str:
    payload = json.dumps(block.to_payload(), indent=2, ensure_ascii=False)
    return f"%%{block.marker_name}\n{payload}\n%%"


def strip_metadata_block(
    markdown: str,
    marker_names: Iterable[str] | None = None,
) -> str:
    match = find_metadata_block(markdown, marker_names=marker_names)
    if match is None:
        return markdown

    remainder = markdown[match.end :]
    line_breaks = re.match(r"^(?:\r?\n){1,2}", remainder)
    consumed = 0 if line_breaks is None else line_breaks.end()
    return f"{markdown[:match.start]}{remainder[consumed:]}"


def upsert_metadata_block(
    markdown: str,
    block: MetadataBlock,
    marker_names: Iterable[str] | None = None,
) -> str:
    newline = "\r\n" if "\r\n" in markdown else "\n"
    body = strip_metadata_block(markdown, marker_names=marker_names)
    rendered = render_metadata_block(block)

    if not body:
        return f"{rendered}{newline}"

    return f"{rendered}{newline}{newline}{body}"
