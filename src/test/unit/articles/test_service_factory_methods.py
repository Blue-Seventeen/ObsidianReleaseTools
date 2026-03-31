"""Tests for ArticleService factory methods and repo context integration."""

import pytest
from pathlib import Path

from src.main.articles.service import ArticleService
from src.main.repo_context.context import RepoContext
from src.main.repo_context.selector import get_selector, reset_selector


@pytest.fixture(autouse=True)
def reset_selector_state() -> None:
    """Reset selector state before and after each test."""
    reset_selector()
    yield
    reset_selector()


class TestArticleServiceFactoryMethods:
    """Test ArticleService factory methods for repo context integration."""

    def test_default_uses_memory_repository(self, tmp_path) -> None:
        """Default ArticleService should use in-memory repository."""
        service = ArticleService()

        # Should work without repo context
        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        record = service.scan_file(article_file, vault_root=tmp_path)
        assert record.current_path == "test.md"

    def test_with_db_context_requires_active_context(self, tmp_path) -> None:
        """with_db_context should require active repository context."""
        service = ArticleService.with_db_context()

        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        # Should fail without active context
        with pytest.raises(RuntimeError, match="No valid active repository context"):
            service.scan_file(article_file, vault_root=tmp_path)

    def test_with_db_context_works_with_active_context(self, tmp_path) -> None:
        """with_db_context should work with active repository context."""
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        service = ArticleService.with_db_context()

        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        # Should work with active context
        record = service.scan_file(article_file, vault_root=tmp_path)
        assert record.current_path == "test.md"

        # Verify data was persisted to database
        articles = service.list_articles()
        assert len(articles) == 1

    def test_with_hybrid_repository_memory_mode(self, tmp_path) -> None:
        """with_hybrid_repository in memory mode should not require context."""
        service = ArticleService.with_hybrid_repository(use_db=False)

        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        record = service.scan_file(article_file, vault_root=tmp_path)
        assert record.current_path == "test.md"

    def test_with_hybrid_repository_db_mode_requires_context(self, tmp_path) -> None:
        """with_hybrid_repository in DB mode should require active context."""
        service = ArticleService.with_hybrid_repository(use_db=True)

        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        with pytest.raises(RuntimeError, match="No valid active repository context"):
            service.scan_file(article_file, vault_root=tmp_path)

    def test_with_hybrid_repository_db_mode_with_context(self, tmp_path) -> None:
        """with_hybrid_repository in DB mode should work with context."""
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        service = ArticleService.with_hybrid_repository(use_db=True)

        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        record = service.scan_file(article_file, vault_root=tmp_path)
        assert record.current_path == "test.md"

    def test_db_persists_across_service_instances(self, tmp_path) -> None:
        """Database repository should persist across service instances."""
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        # Create first service and add article
        service1 = ArticleService.with_db_context()
        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        record1 = service1.scan_file(article_file, vault_root=tmp_path)
        article_id = record1.article_id

        # Create second service and verify article exists
        service2 = ArticleService.with_db_context()
        articles = service2.list_articles()

        assert len(articles) == 1
        assert articles[0].article_id == article_id

    def test_custom_metadata_service(self, tmp_path) -> None:
        """Factory methods should accept custom metadata service."""
        from src.main.parser.service import MetadataBlockService

        custom_service = MetadataBlockService(marker_names=("CustomMarker",))
        service = ArticleService.with_db_context(metadata_service=custom_service)

        # Service should use custom metadata service
        assert service.metadata_service is custom_service
        assert service.metadata_service.marker_names == ("CustomMarker",)


class TestArticleServiceUsagePatterns:
    """Test common usage patterns for ArticleService."""

    def test_typical_usage_with_db(self, tmp_path) -> None:
        """Test typical usage pattern with database repository."""
        # Setup: Create test articles
        (tmp_path / "article1.md").write_text("# One\n\nContent 1\n", encoding="utf-8")
        (tmp_path / "article2.md").write_text("# Two\n\nContent 2\n", encoding="utf-8")

        # Setup: Activate context and create service
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        service = ArticleService.with_db_context()

        # Scan vault
        report = service.scan_vault(tmp_path)
        assert report.scanned_count == 2

        # List articles
        articles = service.list_articles()
        assert len(articles) == 2

        # Get by path
        article = service.get_article_by_path("article1.md")
        assert article is not None
        assert article.title == "One"

    def test_memory_mode_for_testing(self, tmp_path) -> None:
        """Test that memory mode works without context setup."""
        # No context setup required
        service = ArticleService()

        article_file = tmp_path / "test.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        # All operations work
        record = service.scan_file(article_file, vault_root=tmp_path)
        assert record.title == "Test"

        articles = service.list_articles()
        assert len(articles) == 1

    def test_context_isolation(self, tmp_path) -> None:
        """Test that different contexts maintain separate data."""
        repo1 = tmp_path / "repo1"
        repo2 = tmp_path / "repo2"
        repo1.mkdir()
        repo2.mkdir()

        (repo1 / "article.md").write_text("# Repo1\n", encoding="utf-8")
        (repo2 / "article.md").write_text("# Repo2\n", encoding="utf-8")

        selector = get_selector()

        # Scan repo1
        context1 = RepoContext.from_explicit(repo1)
        with selector.override_context(context1):
            service = ArticleService.with_db_context()
            service.scan_vault(repo1)

            articles1 = service.list_articles()
            assert len(articles1) == 1
            assert articles1[0].title == "Repo1"

        # Scan repo2
        context2 = RepoContext.from_explicit(repo2)
        with selector.override_context(context2):
            service = ArticleService.with_db_context()
            service.scan_vault(repo2)

            articles2 = service.list_articles()
            assert len(articles2) == 1
            assert articles2[0].title == "Repo2"
