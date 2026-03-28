from __future__ import annotations

import hashlib
from typing import Iterable

from src.main.parser.metadata_block import strip_metadata_block


def compute_content_md5(
    markdown: str,
    marker_names: Iterable[str] | None = None,
) -> str:
    body = strip_metadata_block(markdown, marker_names=marker_names)
    return hashlib.md5(body.encode("utf-8")).hexdigest()
