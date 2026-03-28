from __future__ import annotations

from dataclasses import dataclass

from src.main.parser.metadata import (
    DEFAULT_MARKER_VERSION,
    DEFAULT_METADATA_MARKER,
    PublishedPlatformRecord,
)


@dataclass
class ArticleIdentity:
    article_id: str | None
    current_path: str
    title: str
    content_md5: str
    status: str
    updated_at: str
    tags: tuple[str, ...] = ()
    marker_name: str = DEFAULT_METADATA_MARKER
    marker_version: int = DEFAULT_MARKER_VERSION
    metadata_content_md5: str | None = None
    published_platforms: tuple[PublishedPlatformRecord, ...] = ()
    has_metadata_block: bool = False
    content_updated: bool = False


@dataclass
class ArticleRecord:
    id: int
    article_id: str | None
    current_path: str
    title: str
    content_md5: str
    status: str
    updated_at: str
    tags: tuple[str, ...] = ()
    marker_name: str = DEFAULT_METADATA_MARKER
    marker_version: int = DEFAULT_MARKER_VERSION
    metadata_content_md5: str | None = None
    published_platforms: tuple[PublishedPlatformRecord, ...] = ()
    has_metadata_block: bool = False
    content_updated: bool = False


@dataclass
class ArticlePathRecord:
    article_id: str
    path: str
    is_current: bool = False
    is_deleted: bool = False


@dataclass
class VaultScanReport:
    articles: tuple[ArticleRecord, ...] = ()
    scanned_count: int = 0
    tracked_count: int = 0
    untracked_count: int = 0
