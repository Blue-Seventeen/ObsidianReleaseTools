"""Test fixtures for integration tests.

This module provides reusable fixtures for integration testing,
especially for repository context setup.
"""

import tempfile
from pathlib import Path
from typing import Generator

import pytest

from src.main.repo_context import RepoContext, get_selector, reset_selector
from src.main.services import build_platform_services
from src.main.web.app import create_app


@pytest.fixture
def reset_selector_state() -> None:
    """Reset selector state before and after each test."""
    reset_selector()
    yield
    reset_selector()


@pytest.fixture
def test_repository(tmp_path: Path) -> Generator[Path, None, None]:
    """Create a test repository with runtime directory."""
    repo_path = tmp_path / "test_repo"
    repo_path.mkdir()
    (repo_path / ".hack3rxPublisher").mkdir()

    yield repo_path

    # Cleanup is handled by tmp_path


@pytest.fixture
def repository_context(test_repository: Path) -> RepoContext:
    """Create a repository context for testing."""
    return RepoContext.from_explicit(test_repository, repo_id="test-repo")


@pytest.fixture
def active_repository_context(
    test_repository: Path,
    repository_context: RepoContext,
) -> RepoContext:
    """Create and activate a repository context."""
    selector = get_selector()
    selector.set_active_context(repository_context)
    return repository_context


@pytest.fixture
def app_with_context(
    tmp_path: Path,
    active_repository_context: RepoContext,
):
    """Create Flask app with active repository context."""
    app = create_app(
        root_path=tmp_path,
        repo_context=active_repository_context,
        testing=True,
    )
    return app


@pytest.fixture
def app_with_client(
    tmp_path: Path,
    active_repository_context: RepoContext,
):
    """Create Flask app with test client and active repository context."""
    app = create_app(
        root_path=tmp_path,
        repo_context=active_repository_context,
        testing=True,
    )
    return app, app.test_client()


@pytest.fixture
def services_with_context(
    tmp_path: Path,
    active_repository_context: RepoContext,
):
    """Create platform services with active repository context."""
    return build_platform_services(
        root_path=tmp_path,
        enable_databases=True,
    )


# Fixture for creating test articles
@pytest.fixture
def test_articles(tmp_path: Path) -> Generator[Path, None, None]:
    """Create a temporary directory with test articles."""
    articles_path = tmp_path / "articles"
    articles_path.mkdir()

    # Create test articles
    (articles_path / "article1.md").write_text(
        "# Article One\n\nContent one.\n", encoding="utf-8"
    )
    (articles_path / "article2.md").write_text(
        "# Article Two\n\nContent two.\n", encoding="utf-8"
    )

    yield articles_path


# Fixture for creating test plugins
@pytest.fixture
def test_plugins(tmp_path: Path) -> Generator[Path, None, None]:
    """Create a temporary directory with test plugins."""
    plugins_path = tmp_path / "plugins"
    plugins_path.mkdir()

    # Create a simple test plugin
    plugin_dir = plugins_path / "test-plugin"
    plugin_dir.mkdir()

    (plugin_dir / "manifest.json").write_text(
        """
{
    "id": "test-plugin",
    "name": "Test Plugin",
    "version": "1.0.0",
    "description": "A test plugin for integration testing",
    "entry": "main.py"
}
""",
        encoding="utf-8",
    )

    (plugin_dir / "main.py").write_text(
        """
def register(registry):
    pass
""",
        encoding="utf-8",
    )

    yield plugins_path
