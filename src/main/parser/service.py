from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from src.main.parser.attachments import extract_attachments
from src.main.parser.fingerprint import compute_content_md5
from src.main.parser.markdown import extract_tags, extract_title
from src.main.parser.metadata import (
    DEFAULT_MARKER_VERSION,
    DEFAULT_METADATA_MARKER,
    MetadataBlock,
    PublishedPlatformRecord,
)
from src.main.parser.metadata_block import (
    parse_metadata_block,
    render_metadata_block,
    strip_metadata_block,
    upsert_metadata_block,
)


@dataclass
class ParsedMarkdownDocument:
    raw_text: str
    body_text: str
    content_md5: str
    title: str
    tags: tuple[str, ...]
    attachments: tuple[str, ...]
    metadata: MetadataBlock | None


class MetadataBlockService:
    """Facade used by article services to parse and write metadata blocks."""

    def __init__(
        self,
        marker_names: Iterable[str] | None = None,
        default_marker_name: str = DEFAULT_METADATA_MARKER,
    ) -> None:
        self.default_marker_name = default_marker_name
        self.marker_names = tuple(marker_names or (default_marker_name,))

    def build_metadata_block(
        self,
        article_id: str | None = None,
        content_md5: str | None = None,
        published_platforms: Iterable[PublishedPlatformRecord] | None = None,
        marker_name: str | None = None,
    ) -> MetadataBlock:
        return MetadataBlock(
            marker_name=marker_name or self.default_marker_name,
            marker_version=DEFAULT_MARKER_VERSION,
            article_id=article_id,
            content_md5=content_md5,
            published_platforms=list(published_platforms or ()),
        )

    def parse_metadata_block(self, markdown: str) -> MetadataBlock | None:
        return parse_metadata_block(markdown, marker_names=self.marker_names)

    def render_metadata_block(self, block: MetadataBlock) -> str:
        return render_metadata_block(block)

    def strip_metadata_block(self, markdown: str) -> str:
        return strip_metadata_block(markdown, marker_names=self.marker_names)

    def compute_content_md5(self, markdown: str) -> str:
        return compute_content_md5(markdown, marker_names=self.marker_names)

    def upsert_metadata_block(self, markdown: str, block: MetadataBlock) -> str:
        return upsert_metadata_block(markdown, block, marker_names=self.marker_names)

    def parse_markdown(
        self,
        markdown: str,
        fallback_title: str | None = None,
    ) -> ParsedMarkdownDocument:
        metadata = self.parse_metadata_block(markdown)
        body_text = self.strip_metadata_block(markdown)
        return ParsedMarkdownDocument(
            raw_text=markdown,
            body_text=body_text,
            content_md5=self.compute_content_md5(markdown),
            title=extract_title(body_text, fallback=fallback_title),
            tags=extract_tags(body_text),
            attachments=extract_attachments(body_text),
            metadata=metadata,
        )
