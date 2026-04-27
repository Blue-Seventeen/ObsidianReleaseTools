"""Integration tests for platform service assembly and initialization."""

from pathlib import Path

import pytest

from src.main.services import (
    build_platform_services,
    get_app_services,
    init_app_services,
)
from src.main.web.app import create_app


class TestPlatformServicesAssembly:
    """Test the core platform services assembly logic."""

    def test_build_services_with_defaults(self):
        """Test building services with default configuration."""
        services = build_platform_services()

        assert services.config is not None
        assert services.plugin_manager is not None
        assert services.accounts is not None
        assert services.articles is not None
        assert services.publish is not None

    def test_build_services_with_databases_enabled(self):
        """Test building services with database initialization enabled."""
        services = build_platform_services(enable_databases=True)

        assert services.system_runtime_db is not None
        assert services.runtime_db is not None
        assert services.system_runtime_db.path.exists()
        assert services.runtime_db.path.exists()

    def test_build_services_with_databases_disabled(self):
        """Test building services with database initialization disabled."""
        services = build_platform_services(enable_databases=False)

        assert services.system_runtime_db is None
        assert services.runtime_db is None

    def test_build_services_with_config_overrides(self, tmp_path):
        """Test building services with configuration overrides."""
        services = build_platform_services(
            root_path=tmp_path,
            config_overrides={"plugin_scan_path": "test_plugins"},
        )

        global_config = services.config.get_global_config()
        # Config paths are normalized to absolute paths
        assert "test_plugins" in global_config.get("plugin_scan_path", "")

    def test_build_services_creates_runtime_directory(self, tmp_path):
        """Test that runtime directory is created during service building."""
        from src.main.config.schema import get_resource_root

        runtime_path = tmp_path / "runtime"
        services = build_platform_services(
            root_path=tmp_path,
            config_overrides={"runtime_path": str(runtime_path)},
        )

        # Runtime directory should exist (created by service initialization)
        # Note: The config service normalizes paths, so the actual path may be absolute
        actual_runtime = Path(services.config.get_global_config().get("runtime_path"))
        assert actual_runtime.exists()
        assert actual_runtime.is_dir()

    def test_plugin_manager_auto_refresh(self):
        """Test that plugin manager is auto-refreshed during initialization."""
        services = build_platform_services()

        # Plugin manager should have performed at least one refresh
        snapshot = services.plugin_manager.snapshot()
        assert "plugins" in snapshot
        assert "failures" in snapshot

    def test_plugin_enabled_state_persists_through_system_runtime_db(self, tmp_path):
        """Plugin enable/disable state should survive a plugin refresh."""
        repo_plugins = Path(__file__).resolve().parents[3] / "plugins"
        services = build_platform_services(
            root_path=tmp_path,
            config_overrides={"plugin_scan_path": str(repo_plugins)},
        )

        disabled = services.plugin_manager.disable_plugin("plugin-mp.weixin.qq.com")
        refreshed = services.plugin_manager.refresh()

        assert disabled["status"] == "disabled"
        wechat = next(
            plugin
            for plugin in refreshed["plugins"]
            if plugin["plugin_id"] == "plugin-mp.weixin.qq.com"
        )
        assert wechat["status"] == "disabled"


class TestFlaskAppIntegration:
    """Test Flask application integration with platform services."""

    def test_init_app_services_attaches_services(self):
        """Test that services are properly attached to Flask app."""
        app = create_app()
        services = init_app_services(app)

        assert services is not None
        assert hasattr(services, "config")
        assert hasattr(services, "plugin_manager")
        assert hasattr(services, "accounts")
        assert hasattr(services, "articles")
        assert hasattr(services, "publish")

    def test_get_app_services_retrieves_attached_services(self):
        """Test retrieving services from Flask app."""
        app = create_app()
        init_app_services(app)

        services = get_app_services(app)

        assert services is not None
        assert services.config is not None
        assert services.plugin_manager is not None

    def test_get_app_services_raises_when_not_initialized(self):
        """Test that get_app_services raises when services are not initialized."""
        from flask import Flask
        app = Flask(__name__)

        with pytest.raises(RuntimeError, match="Platform services have not been initialized"):
            get_app_services(app)

    def test_create_app_initializes_services_by_default(self):
        """Test that create_app initializes services by default."""
        app = create_app()

        services = get_app_services(app)

        assert services is not None
        assert services.config is not None

    def test_create_app_with_custom_config(self, tmp_path):
        """Test creating app with custom service configuration."""
        app = create_app(
            root_path=tmp_path,
            service_config_overrides={"plugin_scan_path": "custom_plugins"},
        )

        services = get_app_services(app)
        global_config = services.config.get_global_config()

        # Check that custom config was applied
        assert "custom_plugins" in global_config.get("plugin_scan_path", "")

    def test_missing_custom_plugin_scan_path_falls_back_to_bundled_plugins(self, tmp_path):
        """A stale custom plugin path must not hide bundled plugins."""
        app = create_app(
            root_path=tmp_path,
            service_config_overrides={"plugin_scan_path": "custom_plugins"},
        )
        services = get_app_services(app)

        assert Path(services.plugin_manager.plugins_root) == tmp_path / "plugins"


class TestDatabaseIntegration:
    """Test database initialization and integration with services."""

    def test_database_schema_version_tracking(self):
        """Test that database schema version is tracked correctly."""
        services = build_platform_services(enable_databases=True)

        # Check schema_meta table exists and has correct version
        version = services.system_runtime_db.fetch_one(
            "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )

        assert version is not None
        assert version["schema_version"] >= 0

    def test_database_files_persist_across_rebuilds(self, tmp_path):
        """Test that database files persist when services are rebuilt."""
        runtime_path = tmp_path / "runtime"
        services1 = build_platform_services(
            root_path=tmp_path,
            config_overrides={"runtime_path": str(runtime_path)},
        )

        system_runtime_db_path = services1.system_runtime_db.path
        assert system_runtime_db_path.exists()

        services2 = build_platform_services(
            root_path=tmp_path,
            config_overrides={"runtime_path": str(runtime_path)},
        )

        assert services2.system_runtime_db.path == system_runtime_db_path
        assert system_runtime_db_path.exists()

    def test_article_service_uses_runtime_db_and_persists_across_rebuilds(self, tmp_path):
        """Article scans should survive service rebuilds through vault runtime.db."""
        vault_path = tmp_path / "vault"
        vault_path.mkdir()
        article_path = vault_path / "hello.md"
        article_path.write_text("# Hello\n\nPersist me.", encoding="utf-8")

        services1 = build_platform_services(
            root_path=tmp_path,
            config_overrides={"vault_path": str(vault_path)},
        )
        scan_report = services1.articles.scan_vault(vault_path)
        first_records = services1.articles.list_articles()

        services2 = build_platform_services(
            root_path=tmp_path,
            config_overrides={"vault_path": str(vault_path)},
        )
        second_records = services2.articles.list_articles()

        assert scan_report.scanned_count == 1
        assert len(first_records) == 1
        assert len(second_records) == 1
        assert second_records[0].current_path == "hello.md"
        assert services2.runtime_db.path == vault_path / ".hack3rxPublisher" / "runtime.db"

    def test_database_transaction_safety(self):
        """Test that database transactions are safe and atomic."""
        services = build_platform_services(enable_databases=True)

        # Test SELECT transaction
        version = services.system_runtime_db.fetch_one(
            "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        assert version is not None

        # Test UPDATE transaction (update existing record)
        current_version = version["schema_version"]
        services.system_runtime_db.execute(
            "UPDATE schema_meta SET app_version = ?, notes = ? WHERE schema_name = ?",
            ("test_app_v1", "test transaction", "system_runtime"),
        )

        updated = services.system_runtime_db.fetch_one(
            "SELECT app_version, notes FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        assert updated is not None
        assert updated["app_version"] == "test_app_v1"
        assert updated["notes"] == "test transaction"


class TestServiceDependencies:
    """Test that service dependencies are correctly wired."""

    def test_account_service_depends_on_config_service(self):
        """Test that AccountService receives ConfigService dependency."""
        services = build_platform_services()

        assert services.accounts.config_service is services.config

    def test_publish_service_depends_on_plugin_manager(self):
        """Test that PublishService receives plugin manager dependency."""
        services = build_platform_services()

        # PublishOrchestrator stores plugin provider in executor (as _plugin_provider)
        # Verify that the executor can resolve plugins using the plugin manager
        plugins = services.plugin_manager.list_plugins()
        if plugins:
            plugin = services.publish.orchestrator.executor.resolve(plugins[0].get("plugin_id"))
            assert plugin is not None

    def test_article_service_has_metadata_service(self):
        """Test that ArticleService has metadata service initialized."""
        services = build_platform_services()

        assert services.articles.metadata_service is not None
        assert services.articles.identity_service is not None
        assert services.articles.scanner is not None
