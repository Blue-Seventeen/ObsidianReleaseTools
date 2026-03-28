from __future__ import annotations

from pathlib import Path

from src.main.articles.identity import ArticleIdentityService
from src.main.articles.models import ArticlePathRecord, ArticleRecord, VaultScanReport
from src.main.articles.repository import ArticleRepository
from src.main.articles.scanner import ArticleScanner
from src.main.parser.metadata import MetadataBlock, PublishedPlatformRecord
from src.main.parser.service import MetadataBlockService


class ArticleService:
    """Facade for article scanning, lookup, metadata writes, and update detection."""

    def __init__(
        self,
        repository: ArticleRepository | None = None,
        metadata_service: MetadataBlockService | None = None,
    ) -> None:
        self.repository = repository or ArticleRepository()
        self.metadata_service = metadata_service or MetadataBlockService()
        self.identity_service = ArticleIdentityService(metadata_service=self.metadata_service)
        self.scanner = ArticleScanner(
            repository=self.repository,
            identity_service=self.identity_service,
        )

    def scan_vault(self, vault_root: Path | str) -> VaultScanReport:
        return self.scanner.scan_vault(vault_root)

    def scan_file(
        self,
        file_path: Path | str,
        vault_root: Path | str | None = None,
    ) -> ArticleRecord:
        return self.scanner.scan_file(file_path, vault_root=vault_root)

    def get_article_by_id(self, article_id: str) -> ArticleRecord | None:
        return self.repository.get_by_article_id(article_id)

    def get_article_by_path(self, path: str) -> ArticleRecord | None:
        return self.repository.get_by_path(path)

    def get_metadata_block(self, file_path: Path | str):
        markdown = Path(file_path).read_text(encoding="utf-8")
        return self.metadata_service.parse_metadata_block(markdown)

    def list_article_paths(self, article_id: str) -> tuple[ArticlePathRecord, ...]:
        return self.repository.list_paths(article_id)

    def list_articles(self) -> tuple[ArticleRecord, ...]:
        return self.repository.list_articles()

    def write_metadata_block_back_to_file(
        self,
        file_path: Path | str,
        vault_root: Path | str | None = None,
        article_id: str | None = None,
        published_platforms: tuple[PublishedPlatformRecord, ...] | None = None,
        marker_name: str | None = None,
    ) -> MetadataBlock:
        path = Path(file_path)
        markdown = path.read_text(encoding="utf-8")
        existing_metadata = self.metadata_service.parse_metadata_block(markdown)
        metadata = self.identity_service.create_managed_metadata(
            markdown=markdown,
            article_id=(
                article_id
                or (None if existing_metadata is None else existing_metadata.article_id)
            ),
            published_platforms=(
                published_platforms
                if published_platforms is not None
                else (
                    ()
                    if existing_metadata is None
                    else tuple(existing_metadata.published_platforms)
                )
            ),
            marker_name=(
                marker_name
                or self.metadata_service.default_marker_name
                if existing_metadata is None
                else existing_metadata.marker_name
            ),
        )

        updated_markdown = self.metadata_service.upsert_metadata_block(markdown, metadata)
        path.write_text(updated_markdown, encoding="utf-8")

        root = Path(vault_root) if vault_root is not None else path.parent
        self.scan_file(path, vault_root=root)
        return metadata

    def detect_content_updated(self, file_path: Path | str) -> bool:
        markdown = Path(file_path).read_text(encoding="utf-8")
        metadata = self.metadata_service.parse_metadata_block(markdown)
        if metadata is None or metadata.content_md5 is None:
            return False
        return self.metadata_service.compute_content_md5(markdown) != metadata.content_md5
