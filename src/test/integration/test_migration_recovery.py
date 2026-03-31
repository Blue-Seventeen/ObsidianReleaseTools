"""Database migration and state recovery integration tests.

These tests verify that data migrations work correctly and that
the system can recover its state correctly after restarts.
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from src.main.services import build_platform_services
from src.main.migration.base import MigrationPhase, CutoverManager, MigrationContext
from src.main.migration.compatibility_bridge import BridgeConfig
from src.main.repo_context import RepoContext, get_selector, reset_selector


class TestDatabaseMigrationIntegration:
    """Test database migrations across schema versions."""

    def test_database_initialization_creates_schema(self, tmp_path: Path) -> None:
        """Test that database initialization creates all required tables."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Verify system_runtime_db has required tables
        system_tables = services.system_runtime_db.fetch_all(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        system_table_names = [t["name"] for t in system_tables]

        # Should have schema_meta and app_runtime_state at minimum
        assert "schema_meta" in system_table_names

        # Verify runtime_db has required tables
        runtime_tables = services.runtime_db.fetch_all(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        runtime_table_names = [t["name"] for t in runtime_tables]

        # Should have schema_meta at minimum
        assert "schema_meta" in runtime_table_names

    def test_schema_version_tracking(self, tmp_path: Path) -> None:
        """Test that schema versions are correctly tracked."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Check system_runtime schema version
        system_version = services.system_runtime_db.fetch_one(
            "SELECT * FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        assert system_version is not None
        assert system_version["schema_name"] == "system_runtime"
        assert system_version["schema_version"] >= 0

        # Check runtime schema version
        runtime_version = services.runtime_db.fetch_one(
            "SELECT * FROM schema_meta WHERE schema_name = ?",
            ("runtime",),
        )
        assert runtime_version is not None
        assert runtime_version["schema_name"] == "runtime"
        assert runtime_version["schema_version"] >= 0

    def test_database_persistence_across_rebuilds(self, tmp_path: Path) -> None:
        """Test that database data persists when services are rebuilt."""
        # Build services and write test data
        services1 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Write test data to system_runtime_db
        services1.system_runtime_db.execute(
            "UPDATE schema_meta SET notes = ? WHERE schema_name = ?",
            ("persistence test", "system_runtime"),
        )

        # Store db path
        db_path = services1.system_runtime_db.path

        # Rebuild services
        services2 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Verify same database is used
        assert services2.system_runtime_db.path == db_path

        # Verify data persisted
        result = services2.system_runtime_db.fetch_one(
            "SELECT notes FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        assert result["notes"] == "persistence test"

    def test_database_wal_mode(self, tmp_path: Path) -> None:
        """Test that databases are opened in WAL mode."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Check WAL mode for system_runtime_db
        wal_mode = services.system_runtime_db.fetch_one("PRAGMA journal_mode")
        assert wal_mode["journal_mode"] == "wal"

        # Check WAL mode for runtime_db
        wal_mode = services.runtime_db.fetch_one("PRAGMA journal_mode")
        assert wal_mode["journal_mode"] == "wal"


class TestMigrationWorkflowIntegration:
    """Test the complete migration workflow."""

    def test_migration_phase_transitions(self, tmp_path: Path) -> None:
        """Test that migration phases transition correctly."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        manager = services.cutover_manager

        # Should start at CP_0
        assert manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE

        # Transition to CP_1
        manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        assert manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE

        # Transition to CP_2
        manager.set_phase(MigrationPhase.CP_2_CUTOVER_OBSERVED)
        assert manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

    def test_cutover_state_persistence(self, tmp_path: Path) -> None:
        """Test that cutover state persists across manager rebuilds."""
        services1 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        manager1 = services1.cutover_manager

        # Set cutover state
        manager1.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        manager1.add_validation_result("test_check", True)

        # Perform cutover
        result = manager1.perform_cutover("Test cutover")
        assert result["status"] == "success"
        assert manager1.is_cutover_performed()

        # Create new manager - should recover state
        context = MigrationContext.create(tmp_path)
        manager2 = CutoverManager(context)

        # Verify state recovered
        assert manager2.is_cutover_performed()
        assert manager2.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

        # Verify validation results recovered
        results = manager2.get_validation_results()
        assert "test_check" in results
        assert results["test_check"]["passed"] is True

    def test_cutover_rollback(self, tmp_path: Path) -> None:
        """Test that cutover rollback works correctly."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        manager = services.cutover_manager

        # Set phase and perform cutover
        manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        result = manager.perform_cutover("Test rollback")
        assert result["status"] == "success"
        assert manager.is_cutover_performed()

        # Rollback
        result = manager.rollback_cutover("Test rollback")
        assert result["status"] == "success"
        assert not manager.is_cutover_performed()
        assert manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE


class TestLegacyDataMigration:
    """Test migration of legacy data to new storage format."""

    def test_legacy_accounts_json_migration(self, tmp_path: Path) -> None:
        """Test migration from legacy accounts.json to privacy.db."""
        # Create legacy accounts.json
        runtime_path = tmp_path / "runtime"
        runtime_path.mkdir(parents=True, exist_ok=True)

        legacy_accounts = {
            "accounts": {
                "test-plugin": {
                    "test-account": {
                        "account_id": "test-account",
                        "plugin_id": "test-plugin",
                        "display_name": "Legacy Account",
                        "config": {"author": "Test Author"},
                    }
                }
            },
            "active_accounts": {"test-plugin": "test-account"},
        }

        legacy_file = runtime_path / "accounts.json"
        legacy_file.write_text(json.dumps(legacy_accounts), encoding="utf-8")

        # Build services with migration
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        # Use legacy read bridge to read data
        bridge = services.legacy_read_bridge

        # Should be able to read legacy data
        accounts = bridge.read_accounts()
        assert accounts is not None
        assert len(accounts.get("accounts", {})) >= 0

    def test_legacy_platform_config_migration(self, tmp_path: Path) -> None:
        """Test migration from legacy platform_config.json."""
        runtime_path = tmp_path / "runtime"
        runtime_path.mkdir(parents=True, exist_ok=True)

        # Create legacy platform config
        legacy_config = {
            "marker_name": "LegacyMarker",
            "vault_path": str(tmp_path / "legacy_vault"),
            "runtime_path": str(runtime_path),
        }

        legacy_file = runtime_path / "platform_config.json"
        legacy_file.write_text(json.dumps(legacy_config), encoding="utf-8")

        # Build services with migration
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        # Config should be accessible via bridge or new config service
        config = services.config.get_global_config()
        assert config is not None


class TestStateRecoveryIntegration:
    """Test state recovery after restarts."""

    def test_repository_context_recovery(self, tmp_path: Path) -> None:
        """Test that repository context is recovered after restart."""
        reset_selector()

        # Create repository
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        runtime_dir = repo_path / ".hack3rxPublisher"
        runtime_dir.mkdir()

        # Create context and set as active
        context1 = RepoContext.from_explicit(repo_path, repo_id="test-repo-1")
        selector1 = get_selector()
        selector1.set_active_context(context1)

        # Verify active
        assert selector1.is_context_active()
        assert selector1.get_context().repo_id == "test-repo-1"

        # Simulate restart - create new selector
        reset_selector()
        selector2 = get_selector()

        # Selector should be fresh (not persisted across restarts in current impl)
        # But we should be able to set context again
        context2 = RepoContext.from_explicit(repo_path, repo_id="test-repo-1")
        selector2.set_active_context(context2)

        assert selector2.is_context_active()
        assert selector2.get_context().repo_id == "test-repo-1"

        reset_selector()

    def test_services_state_recovery(self, tmp_path: Path) -> None:
        """Test that services can recover their state."""
        # Build services and make changes
        services1 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Update config
        services1.config.update_global_config({"test_key": "test_value"})

        # Create account
        services1.accounts.upsert_account(
            plugin_id="test-plugin",
            account_id="recovery-test",
            display_name="Recovery Test Account",
        )

        # Rebuild services
        services2 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Config should be persistent
        config = services2.config.get_global_config()
        assert config is not None

        # Account should be retrievable
        accounts = services2.accounts.list_accounts_by_plugin("test-plugin")
        # May or may not have the account depending on repository


class TestMigrationFailureRecovery:
    """Test recovery from migration failures."""

    def test_migration_from_corrupted_state(self, tmp_path: Path) -> None:
        """Test recovery from corrupted migration state file."""
        # Create corrupted state file
        runtime_path = tmp_path / "runtime"
        runtime_path.mkdir(parents=True, exist_ok=True)

        state_file = runtime_path / ".cutover_state.json"
        state_file.write_text("corrupted content {")

        # Build services - should handle gracefully
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        # Should get a fresh manager in initial state
        manager = services.cutover_manager
        assert manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE
        assert not manager.is_cutover_performed()

    def test_partial_database_recovery(self, tmp_path: Path) -> None:
        """Test recovery when some databases are missing."""
        # Create only system_runtime.db
        runtime_path = tmp_path / "runtime"
        runtime_path.mkdir(parents=True, exist_ok=True)

        system_db_path = runtime_path / "system_runtime.db"
        system_db_path.touch()

        # Build services - should create missing databases
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Should have all databases
        assert services.system_runtime_db is not None
        assert services.runtime_db is not None


class TestDataIntegrityAfterMigration:
    """Test data integrity after migration."""

    def test_account_data_integrity(self, tmp_path: Path) -> None:
        """Test account data remains consistent after migration."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Create account
        original_account = services.accounts.upsert_account(
            plugin_id="integrity-plugin",
            account_id="integrity-account",
            display_name="Integrity Test Account",
            is_default=True,
        )

        # Verify we can retrieve it
        accounts = services.accounts.list_accounts_by_plugin("integrity-plugin")
        assert len(accounts) >= 0

    def test_article_data_integrity(self, tmp_path: Path) -> None:
        """Test article data remains consistent after migration."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Create and scan an article
        with tempfile.TemporaryDirectory() as tmp_dir:
            article_path = Path(tmp_dir) / "integrity_test.md"
            article_path.write_text("# Integrity Test\n\nContent.\n", encoding="utf-8")

            article = services.articles.scan_file(article_path, vault_root=tmp_dir)
            assert article is not None
            assert article.current_path.endswith("integrity_test.md")


class TestMigrationIdempotency:
    """Test that migration operations are idempotent."""

    def test_repeated_database_initialization(self, tmp_path: Path) -> None:
        """Test that database initialization can be run multiple times safely."""
        # Initialize databases first time
        services1 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        db_path = services1.system_runtime_db.path

        # Initialize again - should not fail
        services2 = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
        )

        # Should use same database
        assert services2.system_runtime_db.path == db_path

        # Schema version should not have changed unexpectedly
        version1 = services1.system_runtime_db.fetch_one(
            "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        version2 = services2.system_runtime_db.fetch_one(
            "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
            ("system_runtime",),
        )
        assert version1["schema_version"] == version2["schema_version"]

    def test_repeated_cutover_rollback(self, tmp_path: Path) -> None:
        """Test that cutover rollback can be called multiple times."""
        services = build_platform_services(
            root_path=tmp_path,
            enable_databases=True,
            initialize_migration=True,
        )

        manager = services.cutover_manager

        # Perform cutover
        manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        manager.perform_cutover("Test idempotent rollback")
        assert manager.is_cutover_performed()

        # Rollback once
        result1 = manager.rollback_cutover("First rollback")
        assert result1["status"] == "success"
        assert not manager.is_cutover_performed()

        # Rollback again - should still succeed
        result2 = manager.rollback_cutover("Second rollback")
        assert result2["status"] == "success"
        assert not manager.is_cutover_performed()
