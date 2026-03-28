from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from src.main.articles.models import ArticleIdentity
from src.main.parser.metadata import MetadataBlock, PublishedPlatformRecord
from src.main.parser.service import MetadataBlockService


class ArticleIdentityService:
    """Build article identity from Markdown content and metadata blocks."""

    def __init__(self, metadata_service: MetadataBlockService | None = None) -> None:
        self.metadata_service = metadata_service or MetadataBlockService()

    def build_from_markdown(
        self,
        markdown: str,
        current_path: str,
        fallback_title: str | None = None,
        updated_at: str | None = None,
    ) -> ArticleIdentity:
        parsed = self.metadata_service.parse_markdown(markdown, fallback_title=fallback_title)
        metadata = parsed.metadata
        article_id = None if metadata is None else metadata.article_id
        metadata_content_md5 = None if metadata is None else metadata.content_md5
        content_updated = bool(
            metadata is not None
            and metadata.content_md5 is not None
            and metadata.content_md5 != parsed.content_md5
        )

        status = "untracked"
        if article_id is not None:
            status = "content_updated" if content_updated else "tracked"

        return ArticleIdentity(
            article_id=article_id,
            current_path=current_path,
            title=parsed.title or fallback_title or Path(current_path).stem,
            content_md5=parsed.content_md5,
            status=status,
            updated_at=updated_at or datetime.now(tz=timezone.utc).astimezone().isoformat(),
            tags=parsed.tags,
            marker_name=(
                self.metadata_service.default_marker_name
                if metadata is None
                else metadata.marker_name
            ),
            marker_version=1 if metadata is None else metadata.marker_version,
            metadata_content_md5=metadata_content_md5,
            published_platforms=()
            if metadata is None
            else tuple(metadata.published_platforms),
            has_metadata_block=metadata is not None,
            content_updated=content_updated,
        )

    def build_from_file(
        self,
        file_path: Path | str,
        vault_root: Path | str | None = None,
    ) -> ArticleIdentity:
        path = Path(file_path)
        root = None if vault_root is None else Path(vault_root)
        markdown = path.read_text(encoding="utf-8")
        relative_path = self._to_relative_path(path, root)
        modified_at = datetime.fromtimestamp(
            path.stat().st_mtime,
            tz=timezone.utc,
        ).astimezone()

        return self.build_from_markdown(
            markdown=markdown,
            current_path=relative_path,
            fallback_title=path.stem,
            updated_at=modified_at.isoformat(),
        )

    def create_managed_metadata(
        self,
        markdown: str,
        article_id: str | None = None,
        published_platforms: tuple[PublishedPlatformRecord, ...] | None = None,
        marker_name: str | None = None,
    ) -> MetadataBlock:
        return self.metadata_service.build_metadata_block(
            article_id=article_id or self.generate_article_id(),
            content_md5=self.metadata_service.compute_content_md5(markdown),
            published_platforms=published_platforms,
            marker_name=marker_name,
        )

    @staticmethod
    def generate_article_id() -> str:
        return f"art-{uuid4().hex}"

    @staticmethod
    def _to_relative_path(path: Path, vault_root: Path | None) -> str:
        if vault_root is None:
            return path.name.replace("\\", "/")

        try:
            return path.relative_to(vault_root).as_posix()
        except ValueError:
            return path.name.replace("\\", "/")
