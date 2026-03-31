"""Smoke tests for article identity and resource repository features."""

import pytest
from pathlib import Path

from src.main.articles.db_repository import DatabaseArticleRepository
from src.main.articles.identity import ArticleIdentityService
from src.main.articles.preview import ArticlePreviewService
from src.main.articles.scanner import ArticleScanner
from src.main.articles.service import ArticleService
from src.main.parser.directory import create_default_registry, DirectoryRule
from src.main.parser.service import MetadataBlockService
from src.main.repo_context.context import RepoContext
from src.main.repo_context.selector import get_selector, reset_selector
from src.main.repo_context.accessor import ArticlesAccessor


@pytest.fixture(autouse=True)
def reset_selector_state() -> None:
    """Reset selector state before and after each test."""
    reset_selector()
    yield
    reset_selector()


class TestArticleIdentitySmoke:
    """Smoke tests for article identity tracking."""

    def test_article_identity_lifecycle(self, tmp_path) -> None:
        """Test complete article identity lifecycle."""
        # Setup
        article_file = tmp_path / "article.md"
        article_file.write_text("# Test Article\n\nContent\n", encoding="utf-8")

        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        accessor = ArticlesAccessor()
        repo = DatabaseArticleRepository(accessor)
        metadata_service = MetadataBlockService()
        identity_service = ArticleIdentityService(metadata_service)
        service = ArticleService(repository=repo, metadata_service=metadata_service)

        # 1. Initial scan - no article_id
        record1 = service.scan_file(article_file, vault_root=tmp_path)
        assert record1.article_id is None
        assert record1.status == "untracked"

        # 2. Write metadata block - gets article_id
        metadata = service.write_metadata_block_back_to_file(article_file, vault_root=tmp_path)
        assert metadata.article_id is not None

        record2 = service.scan_file(article_file, vault_root=tmp_path)
        assert record2.article_id is not None
        assert record2.status == "tracked"

        # 3. Update content - article_id stays, content_md5 changes
        # Get the current metadata block content
        original_content = article_file.read_text(encoding="utf-8")
        metadata_block_end = original_content.find("\n\n") + 2
        metadata_block = original_content[:metadata_block_end]

        # Update only the body content, keep metadata block unchanged
        updated_content = metadata_block + "# Test Article\n\nUpdated Content\n"
        article_file.write_text(updated_content, encoding="utf-8")

        # Now content_md5 should differ from metadata.content_md5
        assert service.detect_content_updated(article_file) is True

        record3 = service.scan_file(article_file, vault_root=tmp_path)
        assert record3.article_id == record2.article_id
        assert record3.content_md5 != record2.content_md5
        assert record3.status == "content_updated"

    def test_path_move_reconnection(self, tmp_path) -> None:
        """Test article identity reconnection after path move."""
        article_file = tmp_path / "original.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        accessor = ArticlesAccessor()
        repo = DatabaseArticleRepository(accessor)
        metadata_service = MetadataBlockService()
        service = ArticleService(repository=repo, metadata_service=metadata_service)

        # Write metadata and get article_id
        metadata = service.write_metadata_block_back_to_file(article_file, vault_root=tmp_path)
        article_id = metadata.article_id

        # Move file
        new_file = tmp_path / "moved.md"
        article_file.replace(new_file)

        # Scan vault
        service.scan_vault(tmp_path)

        # Verify article_id reconnected
        record = service.get_article_by_id(article_id)
        assert record is not None
        assert record.current_path == "moved.md"
        assert record.article_id == article_id


class TestDirectoryRulesSmoke:
    """Smoke tests for directory rules."""

    def test_default_registry(self) -> None:
        """Test default directory registry creation."""
        registry = create_default_registry()

        # Check standard rules exist
        assert registry.get_rule("folder-tech") is not None
        assert registry.get_rule("folder-drafts") is not None
        assert registry.get_rule("folder-published") is not None

    def test_path_matching(self, tmp_path) -> None:
        """Test directory rule path matching."""
        registry = create_default_registry()

        # Test technical article matching
        rule = registry.match_path("技术文章/2024/test.md")
        assert rule is not None
        assert rule.key in ("folder-tech", "folder-tech-2024")

        # Test drafts matching
        rule = registry.match_path("__drafts__/test.md")
        assert rule is not None
        assert rule.key == "folder-drafts"

    def test_folder_tree(self, tmp_path) -> None:
        """Test folder tree building."""
        registry = create_default_registry()
        tree = registry.build_folder_tree()

        # Should have root folders
        root_names = [node["name"] for node in tree]
        assert "技术文章" in root_names
        assert "草稿箱" in root_names


class TestPreviewServiceSmoke:
    """Smoke tests for preview service."""

    def test_preview_extraction(self, tmp_path) -> None:
        """Test preview extraction from article file."""
        article_file = tmp_path / "article.md"
        article_file.write_text(
            "# Test Article\n\n"
            "This is a test article with enough content "
            "to generate a meaningful preview.\n\n"
            "## Section One\n"
            "- Point one\n"
            "- Point two\n",
            encoding="utf-8",
        )

        preview_service = ArticlePreviewService()
        preview = preview_service.extract_preview(article_file, vault_root=tmp_path)

        assert preview.title == "Test Article"
        assert "test article" in preview.description.lower()
        assert preview.path == "article.md"
        assert "分钟" in preview.estimated_read_time

    def test_preview_response_contract(self, tmp_path) -> None:
        """Test preview response contract for API."""
        article_file = tmp_path / "article.md"
        article_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        preview_service = ArticlePreviewService()
        response = preview_service.build_preview_response(
            article_file,
            vault_root=tmp_path,
            metadata={"status": "tracked"},
        )

        # Verify required fields
        required_fields = [
            "title", "statusText", "description", "path",
            "lastUpdated", "estimatedReadTime", "contentLines",
            "quickActions", "metadata",
        ]

        for field in required_fields:
            assert field in response


class TestVaultScanSmoke:
    """Smoke tests for vault scanning."""

    def test_vault_scan_workflow(self, tmp_path) -> None:
        """Test complete vault scan workflow."""
        # Create test articles
        (tmp_path / "article1.md").write_text("# One\n\nContent 1\n", encoding="utf-8")
        (tmp_path / "article2.md").write_text("# Two\n\nContent 2\n", encoding="utf-8")
        (tmp_path / "subdir").mkdir()
        (tmp_path / "subdir" / "article3.md").write_text("# Three\n\nContent 3\n", encoding="utf-8")

        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        accessor = ArticlesAccessor()
        repo = DatabaseArticleRepository(accessor)
        metadata_service = MetadataBlockService()
        identity_service = ArticleIdentityService(metadata_service)
        scanner = ArticleScanner(repo, identity_service)

        # Scan vault
        report = scanner.scan_vault(tmp_path)

        assert report.scanned_count == 3
        assert report.untracked_count == 3  # No metadata blocks

        # Verify all articles in database
        articles = repo.list_articles()
        assert len(articles) == 3


class TestRepoContextIntegrationSmoke:
    """Smoke tests for repo context integration."""

    def test_articles_accessor(self, tmp_path) -> None:
        """Test ArticlesAccessor with repo context."""
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        accessor = ArticlesAccessor()

        # Should be able to get paths from context
        repo_root = accessor.get_repository_id()
        runtime_db_path = accessor.get_runtime_db_path()

        assert repo_root is not None
        assert "runtime.db" in runtime_db_path
        assert str(tmp_path) in runtime_db_path

    def test_repository_context_switching(self, tmp_path) -> None:
        """Test repository context switching."""
        repo1_path = tmp_path / "repo1"
        repo2_path = tmp_path / "repo2"
        repo1_path.mkdir()
        repo2_path.mkdir()

        selector = get_selector()

        # Create articles in each repo
        (repo1_path / "article.md").write_text("# Repo1\n", encoding="utf-8")
        (repo2_path / "article.md").write_text("# Repo2\n", encoding="utf-8")

        accessor = ArticlesAccessor()

        # Scan repo1
        context1 = RepoContext.from_explicit(repo1_path)
        with selector.override_context(context1):
            repo1 = DatabaseArticleRepository(accessor)
            metadata_service = MetadataBlockService()
            identity_service = ArticleIdentityService(metadata_service)
            scanner = ArticleScanner(repo1, identity_service)
            scanner.scan_file(repo1_path / "article.md", vault_root=repo1_path)

            articles1 = repo1.list_articles()
            assert len(articles1) == 1
            assert articles1[0].title == "Repo1"

        # Scan repo2
        context2 = RepoContext.from_explicit(repo2_path)
        with selector.override_context(context2):
            repo2 = DatabaseArticleRepository(accessor)
            scanner = ArticleScanner(repo2, identity_service)
            scanner.scan_file(repo2_path / "article.md", vault_root=repo2_path)

            articles2 = repo2.list_articles()
            assert len(articles2) == 1
            assert articles2[0].title == "Repo2"
