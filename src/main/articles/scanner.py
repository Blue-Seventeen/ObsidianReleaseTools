from __future__ import annotations

from pathlib import Path

from src.main.articles.identity import ArticleIdentityService
from src.main.articles.models import ArticleRecord, VaultScanReport
from src.main.articles.repository import ArticleRepository


class ArticleScanner:
    """Scan Markdown files from an Obsidian vault into article records."""

    def __init__(
        self,
        repository: ArticleRepository,
        identity_service: ArticleIdentityService,
    ) -> None:
        self.repository = repository
        self.identity_service = identity_service

    def scan_file(
        self,
        file_path: Path | str,
        vault_root: Path | str | None = None,
    ) -> ArticleRecord:
        identity = self.identity_service.build_from_file(file_path, vault_root=vault_root)
        return self.repository.upsert_identity(identity)

    def scan_vault(self, vault_root: Path | str) -> VaultScanReport:
        root = Path(vault_root)
        records = [
            self.scan_file(markdown_file, vault_root=root)
            for markdown_file in sorted(root.rglob("*.md"))
            if markdown_file.is_file()
        ]
        scanned_paths = {item.current_path for item in records}

        stale_paths = [
            item.current_path
            for item in self.repository.list_articles()
            if item.current_path not in scanned_paths
        ]
        for stale_path in stale_paths:
            self.repository.mark_path_deleted(stale_path)

        tracked_count = sum(1 for item in records if item.article_id is not None)
        return VaultScanReport(
            articles=tuple(records),
            scanned_count=len(records),
            tracked_count=tracked_count,
            untracked_count=len(records) - tracked_count,
        )
