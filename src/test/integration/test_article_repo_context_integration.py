"""Integration tests for article services with shared repo context."""

import pytest
from pathlib import Path

from src.main.articles.db_repository import DatabaseArticleRepository
from src.main.articles.identity import ArticleIdentityService
from src.main.articles.preview import ArticlePreviewService
from src.main.articles.scanner import ArticleScanner
from src.main.articles.service import ArticleService
from src.main.parser.directory import create_default_registry
from src.main.repo_context.context import RepoContext
from src.main.repo_context.selector import get_selector, reset_selector
from src.main.repo_context.accessor import ArticlesAccessor


@pytest.fixture(autouse=True)
def reset_selector_state() -> None:
    """Reset selector state before and after each test."""
    reset_selector()
    yield
    reset_selector()


class TestRepoContextIntegration:
    """Integration tests for article services consuming shared repo context."""

    def test_scanner_uses_active_context(self, tmp_path) -> None:
        """Scanner should use vault root from active context."""
        # Create test files
        (tmp_path / "test.md").write_text("# Test\n\nContent\n", encoding="utf-8")

        # Set active context
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        # Create repository with context accessor
        from src.main.repo_context.accessor import ArticlesAccessor
        from src.main.articles.models import ArticleIdentity

        accessor = ArticlesAccessor()
        repo = DatabaseArticleRepository(accessor)

        # Build identity and upsert
        identity_service = ArticleIdentityService()
        identity = identity_service.build_from_file(
            tmp_path / "test.md",
            vault_root=tmp_path,
        )

        record = repo.upsert_identity(identity)

        # Verify record uses repo_id from context
        # Note: article_id is None because file has no metadata block
        assert record.current_path == "test.md"
        assert record.content_md5 == identity.content_md5

    def test_preview_service_with_vault_root(self, tmp_path) -> None:
        """Preview service should extract relative paths correctly."""
        test_file = tmp_path / "subdir" / "test.md"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text("# Test\n\nContent\n", encoding="utf-8")

        preview_service = ArticlePreviewService()
        preview = preview_service.extract_preview(test_file, vault_root=tmp_path)

        assert preview.path == "subdir/test.md"
        assert preview.title == "Test"

    def test_directory_rules_with_article_paths(self, tmp_path) -> None:
        """Directory rules should correctly match article paths."""
        registry = create_default_registry()

        # Test technical article path
        settings = registry.get_inherited_settings("技术文章/2024/react.md")
        assert settings["rule_key"] == "folder-tech-2024" or settings["rule_key"] == "folder-tech"

        # Test drafts path
        settings = registry.get_inherited_settings("__drafts__/test.md")
        assert settings["rule_key"] == "folder-drafts"

    def test_folder_tree_building(self, tmp_path) -> None:
        """Folder tree should be correctly structured."""
        registry = create_default_registry()
        tree = registry.build_folder_tree()

        # Root level folders
        root_names = [node["name"] for node in tree]
        assert "技术文章" in root_names
        assert "生活随笔" in root_names
        assert "读书笔记" in root_names

        # Nested structure
        tech_folder = next(n for n in tree if n["name"] == "技术文章")
        assert "child_folders" in tech_folder
        tech_children = [c["name"] for c in tech_folder["child_folders"]]
        assert "2024" in tech_children

    def test_full_scan_workflow(self, tmp_path) -> None:
        """Test full vault scan with repo context integration."""
        # Create test articles
        (tmp_path / "article1.md").write_text(
            "# Article One\n\nContent one\n",
            encoding="utf-8",
        )
        (tmp_path / "article2.md").write_text(
            "# Article Two\n\nContent two\n",
            encoding="utf-8",
        )

        # Set active context
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        # Create service
        from src.main.repo_context.accessor import ArticlesAccessor
        accessor = ArticlesAccessor()
        repo = DatabaseArticleRepository(accessor)

        identity_service = ArticleIdentityService()
        scanner = ArticleScanner(repo, identity_service)

        # Scan vault
        report = scanner.scan_vault(tmp_path)

        assert report.scanned_count == 2
        assert report.untracked_count == 2  # No metadata blocks

        # Verify articles in database
        articles = repo.list_articles()
        assert len(articles) == 2

    def test_path_move_reconnection_workflow(self, tmp_path) -> None:
        """Test article identity reconnection after path move."""
        # Create article with metadata
        article_file = tmp_path / "notes" / "demo.md"
        article_file.parent.mkdir(parents=True, exist_ok=True)
        article_file.write_text(
            "# Demo\n\nOriginal content\n",
            encoding="utf-8",
        )

        # Set active context
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        # Create service
        from src.main.repo_context.accessor import ArticlesAccessor
        from src.main.parser.service import MetadataBlockService

        accessor = ArticlesAccessor()
        repo = DatabaseArticleRepository(accessor)

        metadata_service = MetadataBlockService()
        identity_service = ArticleIdentityService(metadata_service)
        scanner = ArticleScanner(repo, identity_service)

        # Write metadata block to get article_id
        from src.main.articles.service import ArticleService
        article_service = ArticleService(repository=repo, metadata_service=metadata_service)
        metadata = article_service.write_metadata_block_back_to_file(article_file, vault_root=tmp_path)
        article_id = metadata.article_id

        # Initial scan
        record1 = scanner.scan_file(article_file, vault_root=tmp_path)
        assert record1.article_id == article_id

        # Move file
        new_file = tmp_path / "archive" / "moved.md"
        new_file.parent.mkdir(parents=True, exist_ok=True)
        article_file.replace(new_file)

        # Scan again
        scanner.scan_vault(tmp_path)

        # Verify article_id stayed the same
        record2 = repo.get_by_article_id(article_id)
        assert record2 is not None
        assert record2.current_path == "archive/moved.md"
        assert record2.article_id == article_id

        # Verify path history
        paths = repo.list_paths(article_id)
        path_dict = {p.path: p for p in paths}
        assert "notes/demo.md" in path_dict
        assert "archive/moved.md" in path_dict

    def test_content_update_detection_workflow(self, tmp_path) -> None:
        """Test content update detection across scans."""
        article_file = tmp_path / "demo.md"
        article_file.write_text(
            "# Demo\n\nOriginal\n",
            encoding="utf-8",
        )

        # Set active context
        selector = get_selector()
        context = RepoContext.from_explicit(tmp_path)
        selector.set_active_context(context)

        # Create service
        from src.main.repo_context.accessor import ArticlesAccessor
        from src.main.parser.service import MetadataBlockService

        accessor = ArticlesAccessor()
        repo = DatabaseArticleRepository(accessor)

        metadata_service = MetadataBlockService()
        identity_service = ArticleIdentityService(metadata_service)
        scanner = ArticleScanner(repo, identity_service)

        # Write metadata block
        record1 = scanner.scan_file(article_file, vault_root=tmp_path)
        initial_md5 = record1.content_md5

        # Update content
        article_file.write_text(
            "# Demo\n\nUpdated content\n",
            encoding="utf-8",
        )

        # Scan again
        record2 = scanner.scan_file(article_file, vault_root=tmp_path)

        assert record2.content_md5 != initial_md5
        assert record2.article_id == record1.article_id

    def test_preview_build_response_contract(self, tmp_path) -> None:
        """Test preview service response contract for downstream consumers."""
        article_file = tmp_path / "article.md"
        article_file.write_text(
            "# Test Article\n\n"
            "This is a test article with enough content to generate "
            "a meaningful preview for the UI display.\n\n"
            "## Section One\n"
            "- Point one\n"
            "- Point two\n",
            encoding="utf-8",
        )

        preview_service = ArticlePreviewService()
        response = preview_service.build_preview_response(
            article_file,
            vault_root=tmp_path,
            metadata={"status": "tracked", "article_id": "art-123"},
        )

        # Verify contract fields
        required_fields = [
            "title", "statusText", "description", "path",
            "lastUpdated", "estimatedReadTime", "contentLines",
            "quickActions", "metadata",
        ]

        for field in required_fields:
            assert field in response, f"Missing field: {field}"

        # Verify values
        assert response["title"] == "Test Article"
        assert response["statusText"] == "已跟踪"
        assert response["path"] == "article.md"
        assert len(response["contentLines"]) > 0
        assert len(response["quickActions"]) >= 2
        assert response["metadata"]["article_id"] == "art-123"

    def test_virtual_directory_rules(self, tmp_path) -> None:
        """Test virtual directory rules for drafts and published."""
        registry = create_default_registry()

        # Drafts rule
        drafts_rule = registry.get_rule("folder-drafts")
        assert drafts_rule is not None
        assert drafts_rule.path == "__drafts__"
        assert drafts_rule.tone.value == "accent"
        assert drafts_rule.apply_to_subfolders is False

        # Published rule
        published_rule = registry.get_rule("folder-published")
        assert published_rule is not None
        assert published_rule.path == "__published__"
        assert published_rule.tone.value == "success"
        assert published_rule.apply_to_subfolders is False

        # Virtual paths should match
        assert drafts_rule.matches_path("__drafts__/test.md")
        assert published_rule.matches_path("__published__/test.md")

    def test_repository_isolation_by_context(self, tmp_path) -> None:
        """Test that different repo contexts maintain separate article stores."""
        repo1_path = tmp_path / "repo1"
        repo2_path = tmp_path / "repo2"
        repo1_path.mkdir()
        repo2_path.mkdir()

        # Create article in each repo
        (repo1_path / "article.md").write_text("# Repo1\n", encoding="utf-8")
        (repo2_path / "article.md").write_text("# Repo2\n", encoding="utf-8")

        selector = get_selector()
        accessor = ArticlesAccessor()

        # Scan repo1
        context1 = RepoContext.from_explicit(repo1_path)
        with selector.override_context(context1):
            repo = DatabaseArticleRepository(accessor)
            identity_service = ArticleIdentityService()
            scanner = ArticleScanner(repo, identity_service)
            scanner.scan_file(repo1_path / "article.md", vault_root=repo1_path)

            articles1 = repo.list_articles()
            assert len(articles1) == 1
            assert articles1[0].title == "Repo1"

        # Scan repo2
        context2 = RepoContext.from_explicit(repo2_path)
        with selector.override_context(context2):
            repo = DatabaseArticleRepository(accessor)
            identity_service = ArticleIdentityService()
            scanner = ArticleScanner(repo, identity_service)
            scanner.scan_file(repo2_path / "article.md", vault_root=repo2_path)

            articles2 = repo.list_articles()
            assert len(articles2) == 1
            assert articles2[0].title == "Repo2"

        # Verify databases are separate
        db1_path = repo1_path / ".hack3rxPublisher" / "runtime.db"
        db2_path = repo2_path / ".hack3rxPublisher" / "runtime.db"
        assert db1_path.exists()
        assert db2_path.exists()
