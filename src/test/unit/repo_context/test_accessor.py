"""Tests for repository context accessors."""

import pytest
from pathlib import Path

from src.main.repo_context.accessor import (
    ArticlesAccessor,
    PublishAccessor,
    AnalyticsAccessor,
    AccountsAccessor,
    SystemAccessor,
)
from src.main.repo_context.context import RepoContext
from src.main.repo_context.selector import get_selector, reset_selector


class TestArticlesAccessor:
    """Test cases for ArticlesAccessor."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def test_get_article_repository_path(self, tmp_path: Path):
        """Test getting article repository path."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = ArticlesAccessor()
        assert accessor.get_article_repository_path() == str(repo_path)

    def test_get_runtime_db_path(self, tmp_path: Path):
        """Test getting runtime database path."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = ArticlesAccessor()
        expected_path = str(repo_path / ".hack3rxPublisher" / "runtime.db")
        assert accessor.get_runtime_db_path() == expected_path

    def test_get_repository_id(self, tmp_path: Path):
        """Test getting repository ID."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-123")
        selector = get_selector()
        selector.set_active_context(context)

        accessor = ArticlesAccessor()
        assert accessor.get_repository_id() == "test-repo-123"

    def test_require_context_error(self):
        """Test error when context is required but not available."""
        accessor = ArticlesAccessor()
        with pytest.raises(RuntimeError, match="ArticlesService requires active repository context"):
            accessor.get_article_repository_path()


class TestPublishAccessor:
    """Test cases for PublishAccessor."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def test_get_runtime_db_path(self, tmp_path: Path):
        """Test getting runtime database path."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = PublishAccessor()
        expected_path = str(repo_path / ".hack3rxPublisher" / "runtime.db")
        assert accessor.get_runtime_db_path() == expected_path

    def test_get_repository_root(self, tmp_path: Path):
        """Test getting repository root."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = PublishAccessor()
        assert accessor.get_repository_root() == str(repo_path)

    def test_get_repository_fingerprint(self, tmp_path: Path):
        """Test getting repository fingerprint."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = PublishAccessor()
        assert len(accessor.get_repository_fingerprint()) == 32  # MD5

    def test_get_attachment_root(self, tmp_path: Path):
        """Test getting attachment root."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / "attachments").mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = PublishAccessor()
        assert accessor.get_attachment_root() == str(repo_path / "attachments")


class TestAnalyticsAccessor:
    """Test cases for AnalyticsAccessor."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def test_get_runtime_db_path(self, tmp_path: Path):
        """Test getting runtime database path."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = AnalyticsAccessor()
        expected_path = str(repo_path / ".hack3rxPublisher" / "runtime.db")
        assert accessor.get_runtime_db_path() == expected_path

    def test_get_repository_info(self, tmp_path: Path):
        """Test getting repository information."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-123")
        selector = get_selector()
        selector.set_active_context(context)

        accessor = AnalyticsAccessor()
        info = accessor.get_repository_info()

        assert info["repo_id"] == "test-repo-123"
        assert info["repo_root"] == str(repo_path)
        assert info["repo_fingerprint"] == context.repo_fingerprint
        assert info["source"] == "explicit_override"


class TestAccountsAccessor:
    """Test cases for AccountsAccessor."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def test_get_repository_context_for_stats(self, tmp_path: Path):
        """Test getting repository context for statistics."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-123")
        selector = get_selector()
        selector.set_active_context(context)

        accessor = AccountsAccessor()
        stats_context = accessor.get_repository_context_for_stats()

        assert stats_context["repo_id"] == "test-repo-123"
        assert stats_context["repo_root"] == str(repo_path)
        assert stats_context["repo_fingerprint"] == context.repo_fingerprint

    def test_get_repository_publish_records_path(self, tmp_path: Path):
        """Test getting publish records path."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        accessor = AccountsAccessor()
        expected_path = str(repo_path / ".hack3rxPublisher" / "runtime.db")
        assert accessor.get_repository_publish_records_path() == expected_path


class TestSystemAccessor:
    """Test cases for SystemAccessor."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def test_is_repository_active(self):
        """Test checking if repository is active."""
        accessor = SystemAccessor()

        # Initially no repository
        assert accessor.is_repository_active() is False

        # Add repository
        repo_path = Path("/tmp/test_repo")
        repo_path.mkdir()
        context = RepoContext.from_explicit(repo_path)
        get_selector().set_active_context(context)

        assert accessor.is_repository_active() is True

    def test_get_context_summary_with_context(self, tmp_path: Path):
        """Test getting context summary with active context."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-123")
        get_selector().set_active_context(context)

        accessor = SystemAccessor()
        summary = accessor.get_context_summary()

        assert summary["module"] == "SystemService"
        assert summary["repo_id"] == "test-repo-123"
        assert summary["repo_root"] == str(repo_path)
        assert summary["source"] == "explicit_override"
        assert summary["is_valid"] is True

    def test_get_context_summary_no_context(self):
        """Test getting context summary without active context."""
        accessor = SystemAccessor()
        summary = accessor.get_context_summary()

        assert summary["module"] == "SystemService"
        assert "error" in summary
        assert summary["error"] == "No active repository context"