from __future__ import annotations

from pathlib import Path

from src.main.articles.models import ArticleRecord
from src.main.articles.service import ArticleService


class ArticleWatcher:
    """Thin event adapter around the article service."""

    def __init__(self, article_service: ArticleService) -> None:
        self.article_service = article_service

    def handle_created_or_modified(
        self,
        file_path: Path | str,
        vault_root: Path | str | None = None,
    ) -> ArticleRecord:
        return self.article_service.scan_file(file_path, vault_root=vault_root)

    def handle_deleted(self, path: str) -> ArticleRecord | None:
        return self.article_service.repository.mark_path_deleted(path)

    def handle_moved(
        self,
        old_path: str,
        new_file_path: Path | str,
        vault_root: Path | str | None = None,
    ) -> ArticleRecord:
        self.handle_deleted(old_path)
        return self.handle_created_or_modified(new_file_path, vault_root=vault_root)
