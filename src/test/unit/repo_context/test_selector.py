"""Tests for runtime database selector."""

import pytest
from pathlib import Path
from unittest.mock import patch

from src.main.repo_context.context import RepoContext
from src.main.repo_context.selector import RuntimeDBSelector, get_selector, reset_selector


class TestRuntimeDBSelector:
    """Test cases for RuntimeDBSelector."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def test_set_and_get_context(self, tmp_path: Path):
        """Test setting and getting active context."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = RuntimeDBSelector()

        # Set context
        selector.set_active_context(context)

        # Get context
        retrieved = selector.get_context()
        assert retrieved == context

    def test_no_context_error(self, tmp_path: Path):
        """Test error when no context is active."""
        selector = RuntimeDBSelector()

        with pytest.raises(RuntimeError, match="No valid active repository context"):
            selector.get_context()

    def test_override_context(self, tmp_path: Path):
        """Test context override behavior."""
        repo1 = tmp_path / "repo1"
        repo2 = tmp_path / "repo2"
        repo1.mkdir()
        repo2.mkdir()

        # Create contexts
        context1 = RepoContext.from_explicit(repo1)
        context2 = RepoContext.from_explicit(repo2)

        selector = RuntimeDBSelector()
        selector.set_active_context(context1)

        # Override context
        with selector.override_context(context2):
            # Should return overridden context
            assert selector.get_context().repo_root == str(repo2)

        # Should return original context
        assert selector.get_context().repo_root == str(repo1)

    def test_explicit_context_manager(self, tmp_path: Path):
        """Test explicit context manager."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        selector = RuntimeDBSelector()
        selector.set_active_context(RepoContext.from_explicit(tmp_path / "other"))

        with selector.explicit_context(repo_path, "test-repo-123"):
            assert selector.get_context().repo_root == str(repo_path)
            assert selector.get_context().repo_id == "test-repo-123"

    def test_get_runtime_db_path(self, tmp_path: Path):
        """Test getting runtime database path."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = RuntimeDBSelector()

        selector.set_active_context(context)
        assert selector.get_runtime_db_path() == str(repo_path / ".hack3rxPublisher" / "runtime.db")

    def test_is_context_active(self, tmp_path: Path):
        """Test context active check."""
        selector = RuntimeDBSelector()

        # Initially no context
        assert selector.is_context_active() is False

        # Add context
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        context = RepoContext.from_explicit(repo_path)
        selector.set_active_context(context)

        # Now has context
        assert selector.is_context_active() is True

    def test_lock_context(self, tmp_path: Path):
        """Test context locking behavior."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = RuntimeDBSelector()

        # Set context
        selector.set_active_context(context)

        # Lock and try to modify
        selector._context_lock = True
        with pytest.raises(RuntimeError, match="Context is locked"):
            selector.set_active_context(context)

        with pytest.raises(RuntimeError, match="Context is locked"):
            selector.clear_active_context()

    def test_fallback_context(self, tmp_path: Path):
        """Test fallback context creation."""
        vault_path = tmp_path / "my_vault"
        vault_path.mkdir()

        selector = RuntimeDBSelector()
        context = selector.get_fallback_context(vault_path)

        assert context.source == "unknown"  # Default from Context class
        assert context.repo_root == str(vault_path)


class TestGlobalSelector:
    """Test cases for global selector functions."""

    def test_get_selector_singleton(self):
        """Test that get_selector returns the same instance."""
        selector1 = get_selector()
        selector2 = get_selector()

        assert selector1 is selector2

    def test_reset_selector(self):
        """Test resetting the global selector."""
        # Get selector and modify it
        selector = get_selector()
        selector.set_active_context(RepoContext.from_explicit("/tmp/test"))

        # Reset
        reset_selector()

        # Should get new instance
        new_selector = get_selector()
        assert new_selector is not selector

        # Should be empty
        assert new_selector.is_context_active() is False

    def test_set_from_vault_fallback(self, tmp_path: Path):
        """Test setting context from vault fallback."""
        vault_path = tmp_path / "my_vault"
        vault_path.mkdir()

        selector = get_selector()
        selector.set_from_vault_fallback(vault_path)

        context = selector.get_context()
        assert context.repo_root == str(vault_path)
        assert context.source == "vault_fallback"