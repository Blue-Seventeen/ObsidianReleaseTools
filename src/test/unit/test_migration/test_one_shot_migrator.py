"""Tests for OneShotMigrator and coordinated migration."""

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.main.migration.base import (
    MigrationPhase,
    MigrationStatus,
    MigrationResult,
    MigrationReport,
    MigrationContext,
    CutoverManager,
)
from src.main.migration.one_shot_migrator import OneShotMigrator


class TestOneShotMigrator:
    """Test OneShotMigrator class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.context = MigrationContext.create(self.temp_dir)

        # Create test databases to avoid validation failures
        from src.main.infra.migration import initialize_privacy_db, initialize_system_runtime_db, initialize_runtime_db
        self.context.privacy_db = initialize_privacy_db(self.temp_dir / "test_privacy.db")
        self.context.system_runtime_db = initialize_system_runtime_db(self.temp_dir / "test_system_runtime.db")
        self.context.runtime_db = initialize_runtime_db(self.temp_dir / "test_runtime.db")

        # Create config directory
        (self.temp_dir / "res" / "config").mkdir(parents=True, exist_ok=True)

        # Mock migrators with all required methods
        self.mock_runtime_migrator = MagicMock()
        self.mock_runtime_migrator.migrate.return_value = MigrationResult(
            success=True, message="Runtime migration successful"
        )
        self.mock_runtime_migrator.get_name.return_value = "RuntimePathMigrator"
        self.mock_runtime_migrator.is_legacy_path_active.return_value = False
        self.mock_runtime_migrator.get_legacy_runtime_path.return_value = None
        self.mock_runtime_migrator.get_report.return_value = None

        self.mock_repo_migrator = MagicMock()
        self.mock_repo_migrator.migrate.return_value = MigrationResult(
            success=True, message="Repo migration successful"
        )
        self.mock_repo_migrator.get_name.return_value = "RepoSelectorMigrator"
        self.mock_repo_migrator.validate_shared_context.return_value = (True, [])
        self.mock_repo_migrator.get_report.return_value = None

        self.mock_accounts_migrator = MagicMock()
        self.mock_accounts_migrator.migrate.return_value = MigrationResult(
            success=True, message="Accounts migration successful"
        )
        self.mock_accounts_migrator.get_name.return_value = "AccountsMigrator"
        self.mock_accounts_migrator.stats.migrated_accounts = 10
        self.mock_accounts_migrator.stats.total_accounts = 10
        self.mock_accounts_migrator.stats.unhandled_fields = []
        self.mock_accounts_migrator.stats.default_account_normalizations = []
        self.mock_accounts_migrator.stats.credential_classifications = {}
        self.mock_accounts_migrator._verify_migration.return_value = None
        self.mock_accounts_migrator.get_report.return_value = None

        self.mock_publish_migrator = MagicMock()
        self.mock_publish_migrator.migrate.return_value = MigrationResult(
            success=True, message="Publish migration successful"
        )
        self.mock_publish_migrator.get_name.return_value = "PublishMigrator"
        self.mock_publish_migrator.report.migrated_tasks = 5
        self.mock_publish_migrator.report.total_tasks = 5
        self.mock_publish_migrator.report.warnings = []
        self.mock_publish_migrator.drain_tasks.return_value = MigrationResult(
            success=True, message="Tasks drained"
        )
        self.mock_publish_migrator.get_report.return_value = None

    def test_one_shot_migrator_creation(self):
        """Test creating one-shot migrator."""
        migrator = OneShotMigrator(self.context)

        assert len(migrator.migrators) == 4
        assert "runtime_path" in migrator.migrators
        assert "repo_selector" in migrator.migrators
        assert "accounts" in migrator.migrators
        assert "publish" in migrator.migrators

    def test_full_migration_success(self):
        """Test successful full migration."""
        # Mock migrators
        migrator = OneShotMigrator(self.context, dry_run=True)
        migrator.migrators["runtime_path"] = self.mock_runtime_migrator
        migrator.migrators["repo_selector"] = self.mock_repo_migrator
        migrator.migrators["accounts"] = self.mock_accounts_migrator
        migrator.migrators["publish"] = self.mock_publish_migrator

        # Execute migration
        result = migrator.migrate()

        # Verify all migrators were called
        self.mock_runtime_migrator.migrate.assert_called_once()
        self.mock_repo_migrator.migrate.assert_called_once()
        self.mock_accounts_migrator.migrate.assert_called_once()
        self.mock_publish_migrator.migrate.assert_called_once()

        # Verify result
        assert result.success is True
        assert "All migrations completed successfully" in result.message
        assert migrator.report is not None
        assert migrator.report.status == MigrationStatus.COMPLETED

    def test_migration_failure(self):
        """Test migration failure at runtime_path step."""
        # Make runtime migration fail
        self.mock_runtime_migrator.migrate.return_value = MigrationResult(
            success=False, message="Runtime migration failed", error="Test error"
        )

        migrator = OneShotMigrator(self.context, dry_run=True)
        migrator.migrators["runtime_path"] = self.mock_runtime_migrator
        migrator.migrators["repo_selector"] = self.mock_repo_migrator
        migrator.migrators["accounts"] = self.mock_accounts_migrator
        migrator.migrators["publish"] = self.mock_publish_migrator

        # Execute migration
        result = migrator.migrate()

        # Verify failure
        assert result.success is False
        assert "failed at runtime_path step" in result.message
        assert migrator.report is not None
        assert migrator.report.status == MigrationStatus.FAILED

        # Verify subsequent migrators were not called
        self.mock_repo_migrator.migrate.assert_not_called()
        self.mock_accounts_migrator.migrate.assert_not_called()
        self.mock_publish_migrator.migrate.assert_not_called()

    def test_rollback_all_migrations(self):
        """Test rolling back all migrations."""
        # Setup migration with success
        self.mock_runtime_migrator.migrate.return_value = MigrationResult(
            success=True, message="Runtime migration successful"
        )
        self.mock_repo_migrator.migrate.return_value = MigrationResult(
            success=True, message="Repo migration successful"
        )
        self.mock_accounts_migrator.migrate.return_value = MigrationResult(
            success=True, message="Accounts migration successful"
        )
        self.mock_publish_migrator.migrate.return_value = MigrationResult(
            success=True, message="Publish migration successful"
        )

        # Setup rollback behaviors
        self.mock_runtime_migrator.rollback.return_value = MigrationResult(
            success=True, message="Runtime rollback successful"
        )
        self.mock_repo_migrator.rollback.return_value = MigrationResult(
            success=True, message="Repo rollback successful"
        )
        self.mock_accounts_migrator.rollback.return_value = MigrationResult(
            success=True, message="Accounts rollback successful"
        )
        self.mock_publish_migrator.rollback.return_value = MigrationResult(
            success=True, message="Publish rollback successful"
        )

        migrator = OneShotMigrator(self.context, dry_run=True)
        migrator.migrators["runtime_path"] = self.mock_runtime_migrator
        migrator.migrators["repo_selector"] = self.mock_repo_migrator
        migrator.migrators["accounts"] = self.mock_accounts_migrator
        migrator.migrators["publish"] = self.mock_publish_migrator

        # Execute rollback
        result = migrator.rollback()

        # Verify rollback success
        assert result.success is True
        assert "All migrations rolled back successfully" in result.message

        # Verify all rollback methods were called
        self.mock_publish_migrator.rollback.assert_called_once()
        self.mock_accounts_migrator.rollback.assert_called_once()
        self.mock_repo_migrator.rollback.assert_called_once()
        self.mock_runtime_migrator.rollback.assert_called_once()

    def test_perform_cutover(self):
        """Test cutover operation."""
        # Setup migration
        self.mock_runtime_migrator.migrate.return_value = MigrationResult(
            success=True, message="Runtime migration successful"
        )
        self.mock_repo_migrator.migrate.return_value = MigrationResult(
            success=True, message="Repo migration successful"
        )
        self.mock_accounts_migrator.migrate.return_value = MigrationResult(
            success=True, message="Accounts migration successful"
        )
        self.mock_publish_migrator.migrate.return_value = MigrationResult(
            success=True, message="Publish migration successful"
        )
        self.mock_publish_migrator.drain_tasks.return_value = MigrationResult(
            success=True, message="Tasks drained"
        )

        migrator = OneShotMigrator(self.context, dry_run=True)
        migrator.migrators["runtime_path"] = self.mock_runtime_migrator
        migrator.migrators["repo_selector"] = self.mock_repo_migrator
        migrator.migrators["accounts"] = self.mock_accounts_migrator
        migrator.migrators["publish"] = self.mock_publish_migrator

        # First run migration
        migrator.migrate()

        # Then perform cutover
        result = migrator.perform_cutover("Test cutover reason")

        # Verify cutover success
        assert result.success is True
        assert "Cutover performed successfully" in result.message
        assert "Test cutover reason" in result.details["reason"]

    def test_dry_run_check(self):
        """Test dry-run check."""
        migrator = OneShotMigrator(self.context, dry_run=True)
        migrator.migrators["runtime_path"] = self.mock_runtime_migrator
        migrator.migrators["repo_selector"] = self.mock_repo_migrator
        migrator.migrators["accounts"] = self.mock_accounts_migrator
        migrator.migrators["publish"] = self.mock_publish_migrator

        # Execute dry-run
        result = migrator.dry_run_check()

        # Verify all migrators were called
        self.mock_runtime_migrator.migrate.assert_called_once()
        self.mock_repo_migrator.migrate.assert_called_once()
        self.mock_accounts_migrator.migrate.assert_called_once()
        self.mock_publish_migrator.migrate.assert_called_once()

        # Verify result
        assert result.success is True
        assert "Dry-run check completed" in result.message
        assert "all_passed" in result.details

    def test_migration_plan_generation(self):
        """Test migration plan generation."""
        migrator = OneShotMigrator(self.context)
        plan = migrator.generate_migration_plan()

        # Verify plan structure
        assert "order" in plan
        assert "validation_steps" in plan
        assert "rollback_order" in plan

        # Verify order is correct
        assert len(plan["order"]) == 5
        assert plan["order"][0]["step"] == "runtime_path"
        assert plan["order"][1]["step"] == "repo_selector"
        assert plan["order"][2]["step"] == "accounts"
        assert plan["order"][3]["step"] == "publish"
        assert plan["order"][4]["step"] == "cutover"

        # Verify rollback order is reverse (rollback_order is list of strings)
        assert plan["rollback_order"] == ["publish_rollback", "accounts_rollback", "repo_selector_rollback", "runtime_path_rollback"]

    def test_migration_summary(self):
        """Test migration summary generation."""
        # Run migration
        self.mock_runtime_migrator.migrate.return_value = MigrationResult(
            success=True, message="Runtime migration successful"
        )
        self.mock_runtime_migrator.get_report.return_value = MigrationReport(
            phase=MigrationPhase.CP_1_BRIDGE_ACTIVE,
            status=MigrationStatus.COMPLETED,
            timestamp="2026-03-29T00:00:00Z"
        )

        migrator = OneShotMigrator(self.context, dry_run=True)
        migrator.migrators["runtime_path"] = self.mock_runtime_migrator
        migrator.migrators["repo_selector"] = self.mock_repo_migrator
        migrator.migrators["accounts"] = self.mock_accounts_migrator
        migrator.migrators["publish"] = self.mock_publish_migrator

        # Execute migration
        migrator.migrate()

        # Get summary
        summary = migrator.get_migration_summary()

        # Verify summary structure
        assert "phase" in summary
        assert "cutover_performed" in summary
        assert "migrations" in summary
        assert "validation_results" in summary

        # Verify summary contains all migrators
        for migrator_name in ["runtime_path", "repo_selector", "accounts", "publish"]:
            assert migrator_name in summary["migrations"]

    def test_report_update_with_accounts_data(self):
        """Test report update with accounts migration data."""
        # Setup accounts migrator - ensure stats is properly mocked
        self.mock_accounts_migrator.stats.migrated_accounts = 10
        self.mock_accounts_migrator.stats.total_accounts = 10
        self.mock_accounts_migrator.stats.unhandled_fields = ["test_field"]

        # Create mock stats object for normalizations
        normalization_item = {"plugin_id": "plugin1", "account_id": "acc1", "reason": "test"}
        self.mock_accounts_migrator.stats.default_account_normalizations = [normalization_item]
        self.mock_accounts_migrator.stats.credential_classifications = {
            "plugin1:acc1": {"classification": "password"}
        }

        migrator = OneShotMigrator(self.context, dry_run=True)
        migrator.migrators["runtime_path"] = self.mock_runtime_migrator
        migrator.migrators["repo_selector"] = self.mock_repo_migrator
        migrator.migrators["accounts"] = self.mock_accounts_migrator
        migrator.migrators["publish"] = self.mock_publish_migrator

        # Execute migration
        result = migrator.migrate()

        # Verify migration succeeded
        assert result.success is True

        # Verify report was created
        assert migrator.report is not None
        assert migrator.report.status == MigrationStatus.COMPLETED

        # Verify unhandled_fields was updated
        assert len(migrator.report.unhandled_fields) == 1
        assert "test_field" in migrator.report.unhandled_fields

        # Verify default_account_normalizations was updated
        # The code converts list to dict with plugin_id as key
        assert "plugin1" in migrator.report.default_account_normalizations

        # Verify credential_classifications was updated
        assert "plugin1:acc1" in migrator.report.credential_classifications


if __name__ == "__main__":
    pytest.main([__file__])