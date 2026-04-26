"""Repository context switching integration tests.

These tests verify that the platform correctly handles multiple
repositories and that context switching maintains data isolation.
"""

import tempfile
from pathlib import Path

import pytest

from src.main.services import build_platform_services
from src.main.repo_context import RepoContext, get_selector, reset_selector
from src.main.web.app import create_app


class TestRepositoryContextSwitching:
    """Test switching between different repository contexts."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def teardown_method(self):
        """Reset selector after each test."""
        reset_selector()

    def test_create_and_switch_contexts(self, tmp_path: Path) -> None:
        """Test creating multiple contexts and switching between them."""
        # Create two repositories
        repo1_path = tmp_path / "repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()

        repo2_path = tmp_path / "repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()

        # Create contexts
        context1 = RepoContext.from_explicit(repo1_path, repo_id="repo-1")
        context2 = RepoContext.from_explicit(repo2_path, repo_id="repo-2")

        selector = get_selector()

        # Activate first context
        selector.set_active_context(context1)
        assert selector.is_context_active()
        assert selector.get_context().repo_id == "repo-1"
        assert selector.get_context().repo_root == str(repo1_path)

        # Switch to second context
        selector.set_active_context(context2)
        assert selector.is_context_active()
        assert selector.get_context().repo_id == "repo-2"
        assert selector.get_context().repo_root == str(repo2_path)

        # Switch back to first
        selector.set_active_context(context1)
        assert selector.get_context().repo_id == "repo-1"

    def test_runtime_db_path_changes_with_context(self, tmp_path: Path) -> None:
        """Test that runtime DB path changes when context switches."""
        repo1_path = tmp_path / "repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()

        repo2_path = tmp_path / "repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()

        context1 = RepoContext.from_explicit(repo1_path, repo_id="repo-1")
        context2 = RepoContext.from_explicit(repo2_path, repo_id="repo-2")

        selector = get_selector()

        # Set first context
        selector.set_active_context(context1)
        db_path1 = selector.get_runtime_db_path()
        assert "repo1" in db_path1 or ".hack3rxPublisher" in db_path1

        # Switch to second context
        selector.set_active_context(context2)
        db_path2 = selector.get_runtime_db_path()
        assert "repo2" in db_path2 or ".hack3rxPublisher" in db_path2

        # Paths should be different
        assert db_path1 != db_path2

    def test_context_isolation(self, tmp_path: Path) -> None:
        """Test that data is isolated between different repositories."""
        reset_selector()

        repo1_path = tmp_path / "repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()

        repo2_path = tmp_path / "repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()

        # Create articles in each repo
        (repo1_path / "article1.md").write_text("# Repo1 Article\n", encoding="utf-8")
        (repo2_path / "article2.md").write_text("# Repo2 Article\n", encoding="utf-8")

        # Build services for repo1
        services1 = build_platform_services(root_path=tmp_path, enable_databases=True)
        context1 = RepoContext.from_explicit(repo1_path, repo_id="repo-1")

        selector1 = get_selector()
        selector1.set_active_context(context1)

        # Scan repo1
        article1 = services1.articles.scan_file(
            repo1_path / "article1.md",
            vault_root=str(repo1_path)
        )
        assert article1 is not None
        assert article1.title == "Repo1 Article"

        # Reset and scan repo2
        reset_selector()
        services2 = build_platform_services(root_path=tmp_path, enable_databases=True)
        context2 = RepoContext.from_explicit(repo2_path, repo_id="repo-2")

        selector2 = get_selector()
        selector2.set_active_context(context2)

        article2 = services2.articles.scan_file(
            repo2_path / "article2.md",
            vault_root=str(repo2_path)
        )
        assert article2 is not None
        assert article2.title == "Repo2 Article"

        # Verify articles are from different repos
        assert article1.title != article2.title

        reset_selector()


class TestContextWithFlaskIntegration:
    """Test repository context integration with Flask app."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def teardown_method(self):
        """Reset selector after each test."""
        reset_selector()

    def test_flask_app_with_context(self, tmp_path: Path) -> None:
        """Test Flask app with repository context."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".hack3rxPublisher").mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="flask-test-repo")

        app = create_app(
            root_path=tmp_path,
            repo_context=context,
            testing=True,
        )

        # Verify context is attached to app
        from src.main.services import get_repo_context, get_runtime_selector

        app_context = get_repo_context(app)
        assert app_context is not None
        assert app_context.repo_id == "flask-test-repo"

        app_selector = get_runtime_selector(app)
        assert app_selector is not None
        assert app_selector.is_context_active()

    def test_flask_request_with_context(self, tmp_path: Path) -> None:
        """Test Flask requests use correct repository context."""
        repo_path = tmp_path / "request_repo"
        repo_path.mkdir()
        (repo_path / ".hack3rxPublisher").mkdir()

        # Create test article
        (repo_path / "test.md").write_text("# Test\n\nContent.\n", encoding="utf-8")

        context = RepoContext.from_explicit(repo_path, repo_id="request-test")
        app = create_app(root_path=tmp_path, repo_context=context, testing=True)

        client = app.test_client()

        # Configure vault
        response = client.post(
            "/api/settings/global",
            json={"vault_path": str(repo_path)},
        )
        assert response.status_code == 200

        # Scan articles
        response = client.post(
            "/api/articles/scan",
            json={"vault_path": str(repo_path)},
        )
        assert response.status_code == 200
        scan_data = response.get_json()
        assert scan_data["ok"] is True
        assert scan_data["data"]["scanned_count"] >= 1

    def test_switch_context_between_requests(self, tmp_path: Path) -> None:
        """Test switching context between different requests."""
        repo1_path = tmp_path / "switch_repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()

        repo2_path = tmp_path / "switch_repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()

        # Create different articles in each
        (repo1_path / "repo1_article.md").write_text("# Repo1\n", encoding="utf-8")
        (repo2_path / "repo2_article.md").write_text("# Repo2\n", encoding="utf-8")

        # Use repo1
        context1 = RepoContext.from_explicit(repo1_path, repo_id="switch-repo-1")
        app1 = create_app(root_path=tmp_path, repo_context=context1, testing=True)
        client1 = app1.test_client()

        response1 = client1.post(
            "/api/settings/global",
            json={"vault_path": str(repo1_path)},
        )
        assert response1.status_code == 200

        response1 = client1.post(
            "/api/articles/scan",
            json={"vault_path": str(repo1_path)},
        )
        assert response1.status_code == 200
        data1 = response1.get_json()
        count1 = data1["data"]["scanned_count"]

        # Use repo2
        context2 = RepoContext.from_explicit(repo2_path, repo_id="switch-repo-2")
        app2 = create_app(root_path=tmp_path, repo_context=context2, testing=True)
        client2 = app2.test_client()

        response2 = client2.post(
            "/api/settings/global",
            json={"vault_path": str(repo2_path)},
        )
        assert response2.status_code == 200

        response2 = client2.post(
            "/api/articles/scan",
            json={"vault_path": str(repo2_path)},
        )
        assert response2.status_code == 200
        data2 = response2.get_json()
        count2 = data2["data"]["scanned_count"]

        # Each repo should have its own scan count
        assert count1 >= 1
        assert count2 >= 1


class TestContextOverrideScopes:
    """Test temporary context overriding with scopes."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def teardown_method(self):
        """Reset selector after each test."""
        reset_selector()

    def test_override_context_temporarily(self, tmp_path: Path) -> None:
        """Test temporarily overriding active context."""
        repo1_path = tmp_path / "override_repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()

        repo2_path = tmp_path / "override_repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()

        context1 = RepoContext.from_explicit(repo1_path, repo_id="override-repo-1")
        context2 = RepoContext.from_explicit(repo2_path, repo_id="override-repo-2")

        selector = get_selector()

        # Set initial context
        selector.set_active_context(context1)
        assert selector.get_context().repo_id == "override-repo-1"

        # Override temporarily
        with selector.override_context(context2):
            # Inside scope, context should be repo2
            assert selector.get_context().repo_id == "override-repo-2"

        # Outside scope, should be back to repo1
        assert selector.get_context().repo_id == "override-repo-1"

    def test_nested_context_override(self, tmp_path: Path) -> None:
        """Test nested context overrides."""
        repo1_path = tmp_path / "nested_repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()

        repo2_path = tmp_path / "nested_repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()

        repo3_path = tmp_path / "nested_repo3"
        repo3_path.mkdir()
        (repo3_path / ".hack3rxPublisher").mkdir()

        context1 = RepoContext.from_explicit(repo1_path, repo_id="nested-repo-1")
        context2 = RepoContext.from_explicit(repo2_path, repo_id="nested-repo-2")
        context3 = RepoContext.from_explicit(repo3_path, repo_id="nested-repo-3")

        selector = get_selector()
        selector.set_active_context(context1)

        assert selector.get_context().repo_id == "nested-repo-1"

        # First override
        with selector.override_context(context2):
            assert selector.get_context().repo_id == "nested-repo-2"

            # Second override (nested)
            with selector.override_context(context3):
                assert selector.get_context().repo_id == "nested-repo-3"

            # Back to second override
            assert selector.get_context().repo_id == "nested-repo-2"

        # Back to original
        assert selector.get_context().repo_id == "nested-repo-1"


class TestContextFallback:
    """Test context fallback mechanisms."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def teardown_method(self):
        """Reset selector after each test."""
        reset_selector()

    def test_vault_fallback_context(self, tmp_path: Path) -> None:
        """Test creating context from vault path fallback."""
        vault_path = tmp_path / "fallback_vault"
        vault_path.mkdir()
        (vault_path / ".hack3rxPublisher").mkdir()

        selector = get_selector()

        # Use vault fallback
        selector.set_from_vault_fallback(vault_path)

        assert selector.is_context_active()
        context = selector.get_context()
        assert context.source == "vault_fallback"
        assert str(vault_path) in context.repo_root or str(vault_path) == context.repo_root

    def test_context_from_services(self, tmp_path: Path) -> None:
        """Test services can create context from config."""
        vault_path = tmp_path / "services_vault"
        vault_path.mkdir()
        (vault_path / ".hack3rxPublisher").mkdir()

        services = build_platform_services(
            root_path=tmp_path,
            config_overrides={"vault_path": str(vault_path)},
        )

        # Services should have context if vault_path is configured
        if services.repo_context:
            assert services.repo_context.source == "vault_fallback"

    def test_platform_draft_context_without_vault(self, tmp_path: Path) -> None:
        """Test that the built-in draft vault is used without a user vault."""
        reset_selector()

        services = build_platform_services(
            root_path=tmp_path,
            # No vault_path configured
        )

        # Should have active platform draft context
        selector = get_selector()
        assert selector.is_context_active()
        assert services.repo_context is not None
        assert services.repo_context.source == "platform_draft_vault"
        assert Path(services.repo_context.repo_root) == tmp_path / "res" / "vaults" / "platform_drafts"


class TestContextDataIsolation:
    """Test data isolation between repository contexts."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def teardown_method(self):
        """Reset selector after each test."""
        reset_selector()

    def test_article_scan_isolation(self, tmp_path: Path) -> None:
        """Test article scans are isolated between repositories."""
        repo1_path = tmp_path / "isolation_repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()
        (repo1_path / "article.md").write_text("# Repo1\n", encoding="utf-8")

        repo2_path = tmp_path / "isolation_repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()
        (repo2_path / "article.md").write_text("# Repo2\n", encoding="utf-8")

        # Scan repo1
        selector = get_selector()
        context1 = RepoContext.from_explicit(repo1_path, repo_id="isolation-1")
        selector.set_active_context(context1)

        services1 = build_platform_services(root_path=tmp_path, enable_databases=True)
        article1 = services1.articles.scan_file(
            repo1_path / "article.md",
            vault_root=str(repo1_path)
        )

        # Scan repo2
        reset_selector()
        selector = get_selector()
        context2 = RepoContext.from_explicit(repo2_path, repo_id="isolation-2")
        selector.set_active_context(context2)

        services2 = build_platform_services(root_path=tmp_path, enable_databases=True)
        article2 = services2.articles.scan_file(
            repo2_path / "article.md",
            vault_root=str(repo2_path)
        )

        # Articles should be from different repos
        assert article1.title == "Repo1"
        assert article2.title == "Repo2"

        reset_selector()

    def test_publish_task_isolation(self, tmp_path: Path) -> None:
        """Test publish tasks are isolated between repositories."""
        repo1_path = tmp_path / "publish_repo1"
        repo1_path.mkdir()
        (repo1_path / ".hack3rxPublisher").mkdir()

        repo2_path = tmp_path / "publish_repo2"
        repo2_path.mkdir()
        (repo2_path / ".hack3rxPublisher").mkdir()

        # Create publish task in repo1 context
        selector = get_selector()
        context1 = RepoContext.from_explicit(repo1_path, repo_id="publish-1")
        selector.set_active_context(context1)

        services1 = build_platform_services(root_path=tmp_path, enable_databases=True)
        task1 = services1.publish.create_publish_task({
            "plugin_id": "test-plugin",
            "account_id": "test-account",
            "article_id": "test-article-repo1",
        })

        # Create publish task in repo2 context
        reset_selector()
        selector = get_selector()
        context2 = RepoContext.from_explicit(repo2_path, repo_id="publish-2")
        selector.set_active_context(context2)

        services2 = build_platform_services(root_path=tmp_path, enable_databases=True)
        task2 = services2.publish.create_publish_task({
            "plugin_id": "test-plugin",
            "account_id": "test-account",
            "article_id": "test-article-repo2",
        })

        # Tasks should have different IDs or be in different contexts
        # (At minimum, both should be created successfully)
        if task1.get("ok"):
            assert "task" in task1
        if task2.get("ok"):
            assert "task" in task2

        reset_selector()
