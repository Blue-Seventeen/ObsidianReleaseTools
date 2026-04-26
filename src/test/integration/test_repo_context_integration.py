"""Integration tests for repository context integration with services."""

import pytest
from pathlib import Path
from flask import Flask

from src.main.services import init_app_services, get_repo_context, get_runtime_selector
from src.main.repo_context import RepoContext


class TestRepoContextIntegration:
    """Integration tests for repository context integration."""

    def test_init_services_with_repo_context(self, tmp_path: Path):
        """Test initializing services with repository context."""
        # Create test repository
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        # Create context
        context = RepoContext.from_explicit(repo_path, repo_id="integration-test-repo")

        # Initialize Flask app with repo context
        app = Flask(__name__)
        services = init_app_services(
            app,
            repo_context=context,
        )

        # Verify services have context
        assert services.repo_context is not None
        assert services.repo_context.repo_root == str(repo_path)
        assert services.runtime_selector is not None

        # Verify we can get context from app
        retrieved_context = get_repo_context(app)
        assert retrieved_context.repo_root == str(repo_path)

    def test_init_services_without_context(self):
        """Test initializing services without repository context."""
        app = Flask(__name__)
        services = init_app_services(app)

        # Without a user vault, services use the built-in platform draft vault.
        assert services.repo_context is not None
        assert services.repo_context.source == "platform_draft_vault"
        assert services.runtime_selector is not None

    def test_get_runtime_selector_from_app(self, tmp_path: Path):
        """Test getting runtime selector from Flask app."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        runtime_dir = repo_path / ".hack3rxPublisher"
        runtime_dir.mkdir()

        context = RepoContext.from_explicit(repo_path)
        app = Flask(__name__)
        init_app_services(app, repo_context=context)

        # Get selector from app
        selector = get_runtime_selector(app)
        assert selector is not None

        # Should have active context
        assert selector.is_context_active() is True

    def test_services_with_vault_fallback(self, tmp_path: Path):
        """Test services initialization with vault fallback."""
        vault_path = tmp_path / "my_vault"
        vault_path.mkdir()
        runtime_dir = vault_path / ".hack3rxPublisher"
        runtime_dir.mkdir()

        # Initialize without explicit context
        app = Flask(__name__)
        services = init_app_services(app)

        # Should still have selector
        assert services.runtime_selector is not None

        # Set context through selector (simulating vault fallback)
        selector = services.runtime_selector
        selector.set_from_vault_fallback(vault_path)

        # Should now have context
        assert selector.is_context_active() is True

    def test_multiple_context_switching(self, tmp_path: Path):
        """Test switching between different repository contexts."""
        repo1 = tmp_path / "repo1"
        repo2 = tmp_path / "repo2"
        repo1.mkdir()
        repo2.mkdir()
        (repo1 / ".hack3rxPublisher").mkdir()
        (repo2 / ".hack3rxPublisher").mkdir()

        app = Flask(__name__)
        services = init_app_services(app)

        # Set first context
        context1 = RepoContext.from_explicit(repo1, repo_id="repo1")
        services.runtime_selector.set_active_context(context1)

        # Verify first context
        assert services.runtime_selector.get_context().repo_root == str(repo1)

        # Switch to second context
        context2 = RepoContext.from_explicit(repo2, repo_id="repo2")
        services.runtime_selector.set_active_context(context2)

        # Verify second context
        assert services.runtime_selector.get_context().repo_root == str(repo2)

    def test_context_with_runtime_db(self, tmp_path: Path):
        """Test integration with runtime database."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".hack3rxPublisher").mkdir()

        context = RepoContext.from_explicit(repo_path)
        app = Flask(__name__)
        services = init_app_services(app, repo_context=context)

        # Should have runtime_db
        assert services.runtime_db is not None

        # Should be able to get runtime DB path
        db_path = services.runtime_selector.get_runtime_db_path()
        expected_path = str(repo_path / ".hack3rxPublisher" / "runtime.db")
        assert db_path == expected_path
