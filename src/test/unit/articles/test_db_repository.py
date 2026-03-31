"""Tests for database-backed article repository."""

import pytest
import sqlite3
from pathlib import Path

from src.main.articles.db_repository import (
    DatabaseArticleRepository,
    HybridArticleRepository,
)
from src.main.articles.models import ArticleIdentity
from src.main.repo_context.selector import get_selector, reset_selector


@pytest.fixture(autouse=True)
def reset_selector_state() -> None:
    """Reset selector state before and after each test."""
    reset_selector()
    yield
    reset_selector()


class TestDatabaseArticleRepository:
    """Test DatabaseArticleRepository with shared repo context."""

    def test_requires_active_context(self, tmp_path) -> None:
        """Repository should require active context."""
        reset_selector()

        repo = DatabaseArticleRepository()

        with pytest.raises(RuntimeError, match="No valid active repository context"):
            repo.list_articles()

    def test_creates_database_schema(self, tmp_path) -> None:
        """Repository should create schema on initialization."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = DatabaseArticleRepository()
        db_path = repo._get_db_path()

        # Trigger schema initialization by performing a database operation
        repo.list_articles()

        # Check database exists
        assert Path(db_path).exists()

        # Check tables exist
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='articles'
        """)
        assert cursor.fetchone() is not None

        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='article_path_history'
        """)
        assert cursor.fetchone() is not None

        conn.close()

    def test_upsert_and_get_by_article_id(self, tmp_path) -> None:
        """Test upsert and retrieve by article_id."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = DatabaseArticleRepository()

        identity = ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="Test Article",
            content_md5="abc123",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        )

        record = repo.upsert_identity(identity)

        assert record.article_id == "art-001"
        assert record.current_path == "test.md"
        assert record.id is not None

        retrieved = repo.get_by_article_id("art-001")
        assert retrieved is not None
        assert retrieved.article_id == "art-001"
        assert retrieved.current_path == "test.md"

    def test_upsert_and_get_by_path(self, tmp_path) -> None:
        """Test upsert and retrieve by path."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = DatabaseArticleRepository()

        identity = ArticleIdentity(
            article_id=None,
            current_path="untitled.md",
            title="Untitled",
            content_md5="xyz789",
            status="untracked",
            updated_at="2026-03-29T00:00:00",
        )

        repo.upsert_identity(identity)

        retrieved = repo.get_by_path("untitled.md")
        assert retrieved is not None
        assert retrieved.current_path == "untitled.md"
        assert retrieved.article_id is None

    def test_list_articles(self, tmp_path) -> None:
        """Test listing all articles."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = DatabaseArticleRepository()

        repo.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="a.md",
            title="A",
            content_md5="a",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        repo.upsert_identity(ArticleIdentity(
            article_id="art-002",
            current_path="b.md",
            title="B",
            content_md5="b",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        articles = repo.list_articles()
        assert len(articles) == 2
        assert any(a.article_id == "art-001" for a in articles)
        assert any(a.article_id == "art-002" for a in articles)

    def test_update_existing_article(self, tmp_path) -> None:
        """Test updating existing article."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = DatabaseArticleRepository()

        # Create initial article
        repo.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="Old Title",
            content_md5="old",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        # Update with new content
        updated = repo.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="New Title",
            content_md5="new",
            status="content_updated",
            updated_at="2026-03-29T01:00:00",
        ))

        assert updated.title == "New Title"
        assert updated.content_md5 == "new"
        assert updated.status == "content_updated"

        # Only one record exists
        articles = repo.list_articles()
        assert len(articles) == 1

    def test_path_move_tracking(self, tmp_path) -> None:
        """Test tracking path moves."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = DatabaseArticleRepository()

        # Create article at old path
        repo.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="old/path.md",
            title="Test",
            content_md5="abc",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        # Move to new path
        repo.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="new/path.md",
            title="Test",
            content_md5="abc",
            status="tracked",
            updated_at="2026-03-29T01:00:00",
        ))

        # Check article is at new path
        article = repo.get_by_article_id("art-001")
        assert article is not None
        assert article.current_path == "new/path.md"

        # Check path history
        paths = repo.list_paths("art-001")
        assert len(paths) == 2
        path_dict = {p.path: p for p in paths}

        assert path_dict["old/path.md"].is_current is False
        assert path_dict["new/path.md"].is_current is True

    def test_mark_path_deleted(self, tmp_path) -> None:
        """Test marking path as deleted."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = DatabaseArticleRepository()

        repo.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="Test",
            content_md5="abc",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        deleted = repo.mark_path_deleted("test.md")
        assert deleted is not None
        assert deleted.status == "missing"

        # Path should still be retrievable but with missing status
        record = repo.get_by_path("test.md")
        assert record is not None
        assert record.status == "missing"

    def test_repo_isolation(self, tmp_path) -> None:
        """Test that different repositories are isolated."""
        selector = get_selector()

        # First repo
        selector.set_from_vault_fallback(tmp_path / "repo1")
        from src.main.repo_context.accessor import ArticlesAccessor
        accessor1 = ArticlesAccessor()
        repo1 = DatabaseArticleRepository(accessor1)
        repo1.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="Repo1",
            content_md5="a",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        # Verify repo1 has its article
        articles1 = repo1.list_articles()
        assert len(articles1) == 1
        assert articles1[0].title == "Repo1"

        # Second repo
        selector.set_from_vault_fallback(tmp_path / "repo2")
        accessor2 = ArticlesAccessor()
        repo2 = DatabaseArticleRepository(accessor2)
        repo2.upsert_identity(ArticleIdentity(
            article_id="art-002",
            current_path="test.md",
            title="Repo2",
            content_md5="b",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        # Verify repo2 has only its own article
        articles2 = repo2.list_articles()
        assert len(articles2) == 1
        assert articles2[0].title == "Repo2"

        # Verify databases are separate files
        db1_path = (tmp_path / "repo1" / ".hack3rxPublisher" / "runtime.db")
        db2_path = (tmp_path / "repo2" / ".hack3rxPublisher" / "runtime.db")
        assert db1_path.exists()
        assert db2_path.exists()
        assert db1_path != db2_path


class TestHybridArticleRepository:
    """Test HybridArticleRepository behavior."""

    def test_memory_mode_uses_in_memory_repo(self, tmp_path) -> None:
        """Hybrid repo in memory mode should use in-memory storage."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = HybridArticleRepository(use_db=False)

        identity = ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="Test",
            content_md5="abc",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        )

        repo.upsert_identity(identity)

        # Check article is retrievable
        article = repo.get_by_article_id("art-001")
        assert article is not None

        # Database file should not be created
        assert repo.db_repository is None

    def test_db_mode_uses_database_repo(self, tmp_path) -> None:
        """Hybrid repo in DB mode should use database storage."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        repo = HybridArticleRepository(use_db=True)

        identity = ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="Test",
            content_md5="abc",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        )

        repo.upsert_identity(identity)

        # Check article is retrievable
        article = repo.get_by_article_id("art-001")
        assert article is not None

        # Database should exist
        assert repo.db_repository is not None
        db_path = repo.db_repository._get_db_path()
        assert Path(db_path).exists()

    def test_hybrid_delegates_to_correct_backend(self, tmp_path) -> None:
        """Test that hybrid repo delegates to correct backend."""
        selector = get_selector()
        selector.set_from_vault_fallback(tmp_path)

        # Memory mode
        memory_repo = HybridArticleRepository(use_db=False)
        memory_repo.upsert_identity(ArticleIdentity(
            article_id="art-001",
            current_path="test.md",
            title="Memory",
            content_md5="m",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        # DB mode
        db_repo = HybridArticleRepository(use_db=True)
        db_repo.upsert_identity(ArticleIdentity(
            article_id="art-002",
            current_path="test.md",
            title="Database",
            content_md5="d",
            status="tracked",
            updated_at="2026-03-29T00:00:00",
        ))

        # Each should only see its own data
        memory_articles = memory_repo.list_articles()
        db_articles = db_repo.list_articles()

        assert len(memory_articles) == 1
        assert memory_articles[0].title == "Memory"

        assert len(db_articles) == 1
        assert db_articles[0].title == "Database"
