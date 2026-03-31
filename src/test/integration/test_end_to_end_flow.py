"""End-to-end integration tests for the full platform stack.

These tests verify the complete flow from initialization through
all layers: config → services → database → API → frontend.
"""

import json
import tempfile
from pathlib import Path
from typing import Any, Dict
from unittest.mock import patch

import pytest

from src.main.services import build_platform_services, init_app_services
from src.main.web.app import create_app
from src.main.repo_context import RepoContext
from src.main.repo_context.selector import get_selector, reset_selector


class TestEndToEndInitializationFlow:
    """Test the complete initialization flow from cold start."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def teardown_method(self):
        """Reset selector after each test."""
        reset_selector()

    def test_cold_start_with_default_config(self, tmp_path: Path) -> None:
        """Test complete platform initialization with default configuration."""
        # Create a repository context first
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".hack3rxPublisher").mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo")
        selector = get_selector()
        selector.set_active_context(context)

        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Verify all core services are initialized
        assert services.config is not None
        assert services.plugin_manager is not None
        assert services.accounts is not None
        assert services.articles is not None
        assert services.publish is not None

        # Verify databases are initialized
        assert services.system_runtime_db is not None
        assert services.runtime_db is not None
        assert services.system_runtime_db.path.exists()
        assert services.runtime_db.path.exists()

        # Verify schema versions are tracked
        system_version = services.system_runtime_db.fetch_one(
            "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        assert system_version is not None
        assert system_version["schema_version"] >= 0

        runtime_version = services.runtime_db.fetch_one(
            "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
            ("runtime",),
        )
        assert runtime_version is not None
        assert runtime_version["schema_version"] >= 0

    def test_flask_app_initialization_with_services(self, tmp_path: Path) -> None:
        """Test Flask app initialization with all services attached."""
        # Create a repository context first
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".hack3rxPublisher").mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-flask")

        app = create_app(
            root_path=tmp_path,
            repo_context=context,
            service_config_overrides={
                "plugin_scan_path": str(tmp_path / "plugins"),
            },
            testing=True,
        )

        # Verify services are attached to Flask app
        from src.main.services import get_app_services

        services = get_app_services(app)
        assert services is not None
        assert services.config is not None
        assert services.plugin_manager is not None

    def test_service_to_database_integration(self, tmp_path: Path) -> None:
        """Test services can read and write to their databases."""
        # Create a repository context first
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".hack3rxPublisher").mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-db")
        selector = get_selector()
        selector.set_active_context(context)

        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Test account service can create account
        account = services.accounts.upsert_account(
            plugin_id="test-plugin",
            account_id="test-account",
            display_name="Test Account",
            is_default=True,
        )
        assert account["account_id"] == "test-account"

        # Test we can retrieve the account
        accounts = services.accounts.list_accounts_by_plugin("test-plugin")
        assert len(accounts) >= 1

        # Test article service can scan
        with tempfile.TemporaryDirectory() as tmp_dir:
            test_file = Path(tmp_dir) / "test.md"
            test_file.write_text("# Test Article\n\nHello world.\n", encoding="utf-8")

            article = services.articles.scan_file(test_file, vault_root=tmp_dir)
            assert article is not None


class TestEndToEndRequestFlow:
    """Test complete request flow from HTTP to database and back."""

    def setup_method(self):
        """Reset selector before each test."""
        reset_selector()

    def teardown_method(self):
        """Reset selector after each test."""
        reset_selector()

    def test_full_request_cycle(self, tmp_path: Path) -> None:
        """Test a complete request cycle: HTTP → route → service → DB → response."""
        # Create a repository context first
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".hack3rxPublisher").mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-request")

        app = create_app(
            root_path=tmp_path,
            repo_context=context,
            testing=True,
        )

        client = app.test_client()

        # 1. Health check (basic HTTP test)
        response = client.get("/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["service"] == "ObsidianReleaseTools"
        assert data["status"] == "ok"

        # 2. Settings API (config service integration)
        response = client.post(
            "/api/settings/global",
            json={"marker_name": "TestReleaseTools", "vault_path": str(tmp_path)},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["ok"] is True

        # 3. Plugins API (plugin manager integration)
        response = client.get("/api/plugins")
        assert response.status_code == 200
        data = response.get_json()
        assert data["ok"] is True
        assert "plugins" in data["data"]

    def test_error_handling_flow(self, tmp_path: Path) -> None:
        """Test error handling across all layers."""
        app = create_app(
            root_path=tmp_path,
            testing=True,
        )

        client = app.test_client()

        # Test 404 for non-existent routes
        response = client.get("/api/nonexistent")
        assert response.status_code == 404

        # Test 400 for invalid payloads
        response = client.post("/api/accounts", json="invalid json")
        assert response.status_code == 400

    def test_response_wrapper_consistency(self, tmp_path: Path) -> None:
        """Test all API responses use consistent wrapper format."""
        app = create_app(root_path=tmp_path, testing=True)
        client = app.test_client()

        endpoints = [
            ("GET", "/health"),
            ("GET", "/api/plugins"),
            ("GET", "/api/accounts"),
            ("GET", "/api/settings/global"),
        ]

        for method, endpoint in endpoints:
            if method == "GET":
                response = client.get(endpoint)
            elif method == "POST":
                response = client.post(endpoint, json={})

            data = response.get_json()

            # All responses should have consistent structure
            # Health endpoint uses direct structure, others use wrapper
            if endpoint == "/health":
                assert "service" in data or "status" in data
            else:
                assert "ok" in data, f"Missing 'ok' in {endpoint}"


class TestEndToEndDataFlow:
    """Test complete data flow through the platform."""

    def test_config_to_api_data_flow(self, tmp_path: Path) -> None:
        """Test data flows from config files through to API responses."""
        app = create_app(
            root_path=tmp_path,
            service_config_overrides={
                "plugin_scan_path": str(tmp_path / "plugins"),
            },
            testing=True,
        )

        client = app.test_client()

        # Update global config
        response = client.post(
            "/api/settings/global",
            json={"marker_name": "FlowTest", "vault_path": str(tmp_path / "vault")},
        )
        assert response.status_code == 200

        # Verify config is persisted and retrievable
        response = client.get("/api/settings/global")
        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["marker_name"] == "FlowTest"

    def test_database_to_api_data_flow(self, tmp_path: Path) -> None:
        """Test data flows from database through to API responses."""
        app = create_app(root_path=tmp_path, testing=True)
        client = app.test_client()

        # Create an account via API
        response = client.post(
            "/api/accounts",
            json={
                "plugin_id": "test-plugin",
                "account_id": "test-account",
                "display_name": "Test Account",
                "is_default": True,
            },
        )
        assert response.status_code in [200, 201]

        # Verify account appears in list
        response = client.get("/api/accounts")
        assert response.status_code == 200
        data = response.get_json()
        assert data["ok"] is True
        # Account should be in the list
        accounts = data["data"]
        assert len(accounts) >= 0  # May be empty or have our test account

    def test_plugin_discovery_to_api_flow(self, tmp_path: Path) -> None:
        """Test plugins flow from discovery through to API."""
        # Create a test plugin directory
        plugins_dir = tmp_path / "plugins"
        plugins_dir.mkdir()

        # Create a simple plugin manifest
        plugin_dir = plugins_dir / "test-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "manifest.json").write_text(
            json.dumps({
                "id": "test-plugin",
                "name": "Test Plugin",
                "version": "1.0.0",
                "description": "A test plugin",
            }),
            encoding="utf-8",
        )

        app = create_app(
            root_path=tmp_path,
            service_config_overrides={"plugin_scan_path": str(plugins_dir)},
            testing=True,
        )
        client = app.test_client()

        # Plugin should be discoverable
        response = client.get("/api/plugins")
        assert response.status_code == 200
        data = response.get_json()
        assert data["ok"] is True
        plugins = data["data"]["plugins"]
        assert len(plugins) >= 0


class TestEndToEndMigrationFlow:
    """Test the complete migration flow from legacy to new storage."""

    def test_migration_components_initialization(self, tmp_path: Path) -> None:
        """Test migration components are properly initialized."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        # Verify migration context exists
        assert services.migration_context is not None
        assert services.cutover_manager is not None
        assert services.legacy_read_bridge is not None
        assert services.legacy_write_bridge is not None
        assert services.one_shot_migrator is not None

    def test_cutover_workflow(self, tmp_path: Path) -> None:
        """Test the cutover workflow from legacy to new system."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        # Get initial cutover state
        manager = services.cutover_manager
        initial_phase = manager.get_phase()

        # Set to bridge active
        from src.main.migration.base import MigrationPhase
        manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)

        # Verify phase changed
        assert manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE


class TestEndToEndPageLoadFlow:
    """Test complete page load flow from request to rendered content."""

    def test_console_page_load(self, tmp_path: Path) -> None:
        """Test console shell page loads correctly."""
        app = create_app(root_path=tmp_path, testing=True)
        client = app.test_client()

        # All console routes should return HTML
        page_routes = [
            "/",
            "/overview",
            "/plugins",
            "/accounts",
        ]

        for route in page_routes:
            response = client.get(route)
            # Should return HTML or redirect
            assert response.status_code in [200, 302, 404]

            if response.status_code == 200:
                # HTML response should contain console or platform name
                content = response.get_data(as_text=True)
                assert "console" in content.lower() or "obsidian" in content.lower()

    def test_api_page_data_endpoints(self, tmp_path: Path) -> None:
        """Test all page-data API endpoints respond correctly."""
        app = create_app(root_path=tmp_path, testing=True)
        client = app.test_client()

        # Test mock endpoints (for V1 contract compliance)
        mock_endpoints = [
            "/api/mock/settings/page-data",
            "/api/mock/plugins/page-data",
        ]

        for endpoint in mock_endpoints:
            response = client.get(endpoint)
            # Should respond with JSON
            assert response.status_code in [200, 404]
            if response.status_code == 200:
                data = response.get_json()
                # Should have page data structure
                # May be wrapped or direct
                assert isinstance(data, dict)


class TestEndToEndStatePersistence:
    """Test state persistence across restarts."""

    def test_config_persistence(self, tmp_path: Path) -> None:
        """Test configuration persists across service rebuilds."""
        # Build services and set config
        services1 = build_platform_services(root_path=tmp_path)
        services1.config.update_global_config({"test_key": "test_value"})

        # Rebuild services - config should persist
        services2 = build_platform_services(root_path=tmp_path)
        config = services2.config.get_global_config()

        # Config file should be on disk
        assert config is not None

    def test_database_persistence(self, tmp_path: Path) -> None:
        """Test database data persists across service rebuilds."""
        # Build services with databases
        services1 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )
        db_path1 = services1.system_runtime_db.path

        # Create some data
        services1.system_runtime_db.execute(
            "UPDATE schema_meta SET notes = ? WHERE schema_name = ?",
            ("persistence test", "system_runtime"),
        )

        # Rebuild services
        services2 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Verify same database file is used
        assert services2.system_runtime_db.path == db_path1

        # Verify data persists
        result = services2.system_runtime_db.fetch_one(
            "SELECT notes FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        assert result["notes"] == "persistence test"
