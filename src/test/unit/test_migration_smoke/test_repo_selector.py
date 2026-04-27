"""Tests for active repository selector functionality."""

import tempfile
from pathlib import Path

import pytest

from src.main.repo_context.context import RepoContext
from src.main.repo_context.selector import RuntimeDBSelector, get_selector, reset_selector
from src.test.unit.test_migration_smoke.base import MigrationSmokeTestCase


class TestRuntimeDBSelector(MigrationSmokeTestCase):
    """Test RuntimeDBSelector functionality."""

    def setup_method(self) -> None:
        """Set up test environment with selector reset."""
        super().setup_method()
        reset_selector()

    def teardown_method(self) -> None:
        """Clean up and reset selector."""
        reset_selector()

    def test_selector_initialization(self) -> None:
        """Test selector initialization."""
        selector = get_selector()
        assert selector is not None
        assert selector.active_context is None
        assert not selector.is_context_active()

    def test_set_and_get_active_context(self) -> None:
        """Test setting and getting active context."""
        # Create test repository
        repo_path = self.temp_dir / "test_repo"
        repo_path.mkdir()

        # Create context
        context = RepoContext.from_explicit(repo_path, "test-repo-id")
        selector = get_selector()

        # Set and get context
        selector.set_active_context(context)
        assert selector.is_context_active()

        retrieved_context = selector.get_context()
        assert retrieved_context.repo_root == str(repo_path)
        assert retrieved_context.repo_id == "test-repo-id"
        assert retrieved_context.is_active is True

    def test_context_validation(self) -> None:
        """Test context validation."""
        # Create valid context
        repo_path = self.temp_dir / "valid_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        assert context.validate() is True

        # Create invalid context (non-existent path)
        invalid_context = RepoContext.from_explicit("/non/existent/path")
        assert invalid_context.validate() is False

    def test_get_runtime_db_path(self) -> None:
        """Test getting runtime database path."""
        # Create repository with runtime directory
        repo_path = self.temp_dir / "test_repo"
        runtime_path = repo_path / ".hack3rxPublisher"
        repo_path.mkdir()
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()
        selector.set_active_context(context)

        # Get runtime db path
        db_path = selector.get_runtime_db_path()
        assert db_path == str(runtime_path / "runtime.db")

    def test_get_runtime_db_path_no_context(self) -> None:
        """Test error when no context is available."""
        selector = get_selector()
        with pytest.raises(RuntimeError, match="No valid active repository context"):
            selector.get_runtime_db_path()

    def test_override_context(self) -> None:
        """Test context override functionality."""
        # Set up active context
        repo1 = self.temp_dir / "repo1"
        repo1.mkdir()
        context1 = RepoContext.from_explicit(repo1, "repo1-id")
        selector = get_selector()
        selector.set_active_context(context1)

        # Verify initial context
        assert selector.get_context().repo_root == str(repo1)

        # Override context
        repo2 = self.temp_dir / "repo2"
        repo2.mkdir()
        context2 = RepoContext.from_explicit(repo2, "repo2-id")

        with selector.override_context(context2):
            # Override should be active
            assert selector.get_context().repo_root == str(repo2)
            assert selector.get_context().repo_id == "repo2-id"

        # Override should be cleared
        assert selector.get_context().repo_root == str(repo1)

    def test_explicit_context_manager(self) -> None:
        """Test explicit context manager."""
        repo_path = self.temp_dir / "explicit_repo"
        repo_path.mkdir()

        selector = get_selector()

        # Use explicit context
        with selector.explicit_context(repo_path, "explicit-id"):
            context = selector.get_context()
            assert context.repo_root == str(repo_path)
            assert context.repo_id == "explicit-id"
            assert context.source == "explicit_override"

        # Should be back to original (none)
        assert not selector.is_context_active()

    def test_context_locking(self) -> None:
        """Test context locking functionality."""
        repo_path = self.temp_dir / "locked_repo"
        repo_path.mkdir()
        context = RepoContext.from_explicit(repo_path)
        selector = get_selector()

        # Set active context
        selector.set_active_context(context)

        # Lock context
        with selector.override_context(context):
            # Should not be able to modify
            with pytest.raises(RuntimeError, match="Context is locked"):
                selector.set_active_context(context)

            with pytest.raises(RuntimeError, match="Context is locked"):
                selector.clear_active_context()

        # Should be able to modify after unlock
        selector.set_active_context(context)

    def test_vault_fallback_context(self) -> None:
        """Test vault fallback context functionality."""
        vault_path = self.temp_dir / "vault"
        vault_path.mkdir()

        selector = get_selector()

        # Set from vault fallback
        selector.set_from_vault_fallback(vault_path)
        context = selector.get_context()

        assert context.source == "vault_fallback"
        assert context.repo_root == str(vault_path)
        assert ".hack3rxPublisher" in context.runtime_dir

    def test_context_serialization(self) -> None:
        """Test context serialization and deserialization."""
        repo_path = self.temp_dir / "serializable_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "serializable-id")

        # Serialize to dict
        context_dict = context.to_dict()
        assert context_dict["repo_id"] == "serializable-id"
        assert context_dict["repo_root"] == str(repo_path)
        assert context_dict["is_active"] is False

        # Deserialize from dict
        restored_context = RepoContext.from_dict(context_dict)
        assert restored_context.repo_id == "serializable-id"
        assert restored_context.repo_root == str(repo_path)

    def test_context_fingerprint_generation(self) -> None:
        """Test repository fingerprint generation."""
        repo_path = self.temp_dir / "fingerprint_repo"
        repo_path.mkdir()

        context1 = RepoContext.from_explicit(repo_path)
        context2 = RepoContext.from_explicit(repo_path)

        # Fingerprints must be stable for repository-scoped runtime.db reads.
        assert context1.repo_fingerprint == context2.repo_fingerprint
        assert context1.repo_id == context2.repo_id

        # But both should be valid MD5 hashes
        import re
        assert re.match(r"^[a-f0-9]{32}$", context1.repo_fingerprint)

    def test_context_attachment_root(self) -> None:
        """Test attachment root path resolution."""
        repo_path = self.temp_dir / "attach_repo"
        repo_path.mkdir()
        attach_path = repo_path / "attachments"
        attach_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        assert context.attachment_root == str(attach_path)

        # Without attachments dir
        repo2_path = self.temp_dir / "no_attach_repo"
        repo2_path.mkdir()
        context2 = RepoContext.from_explicit(repo2_path)
        assert context2.attachment_root == str(repo2_path)

    def test_global_selector_singleton(self) -> None:
        """Test that global selector is a singleton."""
        selector1 = get_selector()
        selector2 = get_selector()

        assert selector1 is selector2

        # Reset and verify new instance
        reset_selector()
        selector3 = get_selector()
        assert selector3 is not selector1


class TestRepoContextAccessors(MigrationSmokeTestCase):
    """Test repository context accessors."""

    def setup_method(self) -> None:
        """Set up test environment."""
        super().setup_method()
        reset_selector()

        # Create test repository
        self.repo_path = self.temp_dir / "test_repo"
        self.repo_path.mkdir()
        self.runtime_path = self.repo_path / ".hack3rxPublisher"
        self.runtime_path.mkdir()

        # Set up context
        context = RepoContext.from_explicit(self.repo_path, "test-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

    def teardown_method(self) -> None:
        """Clean up and reset selector."""
        reset_selector()

    def test_publish_accessor(self) -> None:
        """Test publish accessor functionality."""
        from src.main.repo_context.accessor import publish_accessor

        # Test getting runtime db path
        db_path = publish_accessor.get_runtime_db_path()
        assert db_path == str(self.runtime_path / "runtime.db")

        # Test getting repository root
        root = publish_accessor.get_repository_root()
        assert root == str(self.repo_path)

        # Test getting repository fingerprint
        fingerprint = publish_accessor.get_repository_fingerprint()
        assert isinstance(fingerprint, str)
        assert len(fingerprint) == 32  # MD5 hash length

        # Test getting attachment root
        attach_path = self.repo_path / "attachments"
        attach_path.mkdir()
        attach_root = publish_accessor.get_attachment_root()
        assert attach_root == str(attach_path)

    def test_articles_accessor(self) -> None:
        """Test articles accessor functionality."""
        from src.main.repo_context.accessor import articles_accessor

        # Test getting article repository path
        repo_path = articles_accessor.get_article_repository_path()
        assert repo_path == str(self.repo_path)

        # Test getting runtime db path
        db_path = articles_accessor.get_runtime_db_path()
        assert db_path == str(self.runtime_path / "runtime.db")

        # Test getting repository ID
        repo_id = articles_accessor.get_repository_id()
        assert repo_id == "test-repo-id"

    def test_analytics_accessor(self) -> None:
        """Test analytics accessor functionality."""
        from src.main.repo_context.accessor import analytics_accessor

        # Test getting runtime db path
        db_path = analytics_accessor.get_runtime_db_path()
        assert db_path == str(self.runtime_path / "runtime.db")

        # Test getting repository info
        info = analytics_accessor.get_repository_info()
        assert info["repo_id"] == "test-repo-id"
        assert info["repo_root"] == str(self.repo_path)
        assert info["source"] == "explicit_override"
        assert "repo_fingerprint" in info

    def test_accounts_accessor(self) -> None:
        """Test accounts accessor functionality."""
        from src.main.repo_context.accessor import accounts_accessor

        # Test getting repository context for stats
        context = accounts_accessor.get_repository_context_for_stats()
        assert context["repo_id"] == "test-repo-id"
        assert context["repo_root"] == str(self.repo_path)

        # Test getting publish records path
        records_path = accounts_accessor.get_repository_publish_records_path()
        assert records_path == str(self.runtime_path / "runtime.db")

    def test_system_accessor(self) -> None:
        """Test system accessor functionality."""
        from src.main.repo_context.accessor import system_accessor

        # Test repository activity check
        assert system_accessor.is_repository_active() is True

        # Test context summary
        summary = system_accessor.get_context_summary()
        assert summary["repo_id"] == "test-repo-id"
        assert summary["repo_root"] == str(self.repo_path)
        assert summary["is_valid"] is True

    def test_accessor_without_context(self) -> None:
        """Test accessor behavior without active context."""
        from src.main.repo_context.accessor import publish_accessor
        reset_selector()

        # Should raise error when no context is available
        with pytest.raises(RuntimeError, match="PublishService requires active repository context"):
            publish_accessor.get_runtime_db_path()


class TestSelectorIntegration(MigrationSmokeTestCase):
    """Test selector integration with other components."""

    def setup_method(self) -> None:
        """Set up test environment."""
        super().setup_method()
        reset_selector()

    def teardown_method(self) -> None:
        """Clean up and reset selector."""
        reset_selector()

    def test_selector_with_migrator(self) -> None:
        """Test selector integration with migration components."""
        # Create repositories
        repo1 = self.temp_dir / "repo1"
        repo1.mkdir()
        runtime1 = repo1 / ".hack3rxPublisher"
        runtime1.mkdir()

        repo2 = self.temp_dir / "repo2"
        repo2.mkdir()
        runtime2 = repo2 / ".hack3rxPublisher"
        runtime2.mkdir()

        selector = get_selector()

        # Set up primary context
        context1 = RepoContext.from_explicit(repo1, "repo1-id")
        selector.set_active_context(context1)

        # Verify primary context
        assert selector.get_context().repo_root == str(repo1)

        # Use override for secondary repository
        context2 = RepoContext.from_explicit(repo2, "repo2-id")
        with selector.override_context(context2):
            # Verify override is active
            assert selector.get_context().repo_root == str(repo2)
            assert selector.get_runtime_db_path() == str(runtime2 / "runtime.db")

        # Verify original context restored
        assert selector.get_context().repo_root == str(repo1)

    def test_selector_with_cutover_manager(self) -> None:
        """Test selector integration with cutover manager."""
        # Initialize databases
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        # Create repository context
        repo_path = self.temp_dir / "cutover_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "cutover-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        # Verify selector works after cutover
        assert selector.is_context_active()
        assert selector.get_runtime_db_path() == str(runtime_path / "runtime.db")

    def test_selector_error_scenarios(self) -> None:
        """Test error scenarios with selector."""
        selector = get_selector()

        # Error when no context is set
        with pytest.raises(RuntimeError, match="No valid active repository context"):
            selector.get_context()

        # Error with invalid context
        invalid_path = self.temp_dir / "invalid"
        context = RepoContext.from_explicit(invalid_path)
        selector.set_active_context(context)

        with pytest.raises(RuntimeError, match="No valid active repository context"):
            selector.get_context()

    def test_selector_context_switching(self) -> None:
        """Test rapid context switching."""
        selector = get_selector()

        # Create multiple repositories
        repos = []
        for i in range(3):
            repo = self.temp_dir / f"repo_{i}"
            repo.mkdir()
            runtime = repo / ".hack3rxPublisher"
            runtime.mkdir()
            repos.append(repo)

        contexts = []
        for i, repo in enumerate(repos):
            context = RepoContext.from_explicit(repo, f"repo-{i}-id")
            contexts.append(context)

        # Switch contexts rapidly
        for i, context in enumerate(contexts):
            selector.set_active_context(context)
            current_context = selector.get_context()
            assert current_context.repo_root == str(repos[i])
            assert current_context.repo_id == f"repo-{i}-id"
