"""Tests for migration idempotency and safe repeated execution."""

import json
import tempfile
from pathlib import Path
from typing import Any, Dict

import pytest

from src.main.migration.base import MigrationResult, MigrationReport, MigrationPhase, MigrationStatus
from src.test.unit.test_migration_smoke.base import MigrationSmokeTestCase, MockMigrator


class TestIdempotentMigration(MigrationSmokeTestCase):
    """Test that migrations can be safely repeated."""

    def test_migration_repeat_execution_success(self) -> None:
        """Test that repeating a successful migration is safe."""
        # Create migrator that succeeds
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute migration
        result1 = migrator.migrate()
        assert result1.success is True

        # Execute again
        result2 = migrator.migrate()
        assert result2.success is True

        # Both should report success
        assert result1.message == "Mock migration completed"
        assert result2.message == "Mock migration completed"

    def test_migration_repeat_execution_failure_handling(self) -> None:
        """Test that repeating a failed migration doesn't cause issues."""
        # Create migrator that fails
        migrator = MockMigrator(self.context, should_fail=True)

        # Execute migration (fails)
        result1 = migrator.migrate()
        assert result1.success is False

        # Execute again (should still fail cleanly)
        result2 = migrator.migrate()
        assert result2.success is False

        # Both should report failure appropriately
        assert result1.error is not None
        assert result2.error is not None

    def test_migration_report_accumulation(self) -> None:
        """Test that migration reports accumulate properly on repeated runs."""
        # Create migrator that succeeds
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

        # Check report accumulation
        report = migrator.get_report()
        assert report is not None
        assert len(report.results) == 3
        assert all(r.success for r in report.results.values())

    def test_migration_state_consistency(self) -> None:
        """Test that migration state remains consistent across repeats."""
        # Create test database
        db = self.create_test_privacy_db()

        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

            # Verify cutover manager state remains consistent
            self.assert_cutover_state_valid()
            assert self.cutover_manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE

    def test_migration_with_dry_run_repeat(self) -> None:
        """Test that dry-run can be repeated safely."""
        from src.test.unit.test_migration_smoke.base import DryRunMigrator

        # Create migrator with changes
        migrator = DryRunMigrator(self.context, has_changes=True)

        # Run dry-run multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True
            assert result.details["changes_detected"] is True

        # State should remain consistent
        self.assert_cutover_state_valid()


class TestSafeRollback(MigrationSmokeTestCase):
    """Test that rollback is safe and repeatable."""

    def test_rollback_repeat_execution(self) -> None:
        """Test that rollback can be safely repeated."""
        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # First migrate
        migrate_result = migrator.migrate()
        assert migrate_result.success is True

        # Then rollback multiple times
        for i in range(3):
            rollback_result = migrator.rollback()
            assert rollback_result.success is True
            assert rollback_result.message == "Mock rollback completed"

        # Verify migrator state
        assert migrator.migration_called is True
        assert migrator.rollback_called is True

    def test_rollback_after_failure(self) -> None:
        """Test that rollback works after migration failure."""
        # Create failing migrator
        migrator = MockMigrator(self.context, should_fail=True)

        # Migrate (fails)
        migrate_result = migrator.migrate()
        assert migrate_result.success is False

        # Rollback should still work
        rollback_result = migrator.rollback()
        assert rollback_result.success is True

    def test_rollback_state_preservation(self) -> None:
        """Test that rollback preserves appropriate state."""
        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Migrate and rollback
        migrator.migrate()
        migrator.rollback()

        # Cutover manager should still be in valid state
        self.assert_cutover_state_valid()


class TestIdempotencyWithLegacyData(MigrationSmokeTestCase):
    """Test idempotency with legacy data files."""

    def test_accounts_json_migration_repeat_safe(self) -> None:
        """Test that accounts.json migration is repeatable."""
        # Create legacy accounts file
        legacy_data = {
            "accounts": {
                "test-plugin": {
                    "test-account": {
                        "account_id": "test-account",
                        "plugin_id": "test-plugin",
                        "display_name": "Test Account",
                        "config": {}
                    }
                }
            },
            "active_accounts": {
                "test-plugin": "test-account"
            }
        }
        self.create_legacy_accounts_json(legacy_data)

        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

            # Legacy file should still exist (migrator doesn't actually modify in this test)
            assert Path(self.temp_dir / "runtime" / "accounts.json").exists()

    def test_platform_config_migration_repeat_safe(self) -> None:
        """Test that platform_config.json migration is repeatable."""
        # Create legacy config file
        config_data = {
            "marker_name": "test-marker",
            "vault_path": "/test/vault",
            "runtime_path": "/test/runtime",
            "plugin_scan_path": "/test/plugins"
        }
        self.create_legacy_platform_config(config_data)

        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

            # Config file should still exist
            assert Path(self.temp_dir / "runtime" / "platform_config.json").exists()

    def test_mixed_legacy_data_migration_repeat_safe(self) -> None:
        """Test that mixed legacy data migration is repeatable."""
        # Create both legacy files
        accounts_data = {
            "accounts": {"test-plugin": {"test-account": {"account_id": "test-account"}}},
            "active_accounts": {"test-plugin": "test-account"}
        }
        self.create_legacy_accounts_json(accounts_data)

        config_data = {
            "marker_name": "test-marker",
            "vault_path": "/test/vault",
            "runtime_path": "/test/runtime"
        }
        self.create_legacy_platform_config(config_data)

        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

            # Both files should still exist
            assert Path(self.temp_dir / "runtime" / "accounts.json").exists()
            assert Path(self.temp_dir / "runtime" / "platform_config.json").exists()


class TestIdempotencyWithDatabase(MigrationSmokeTestCase):
    """Test idempotency with database operations."""

    def test_database_initialization_idempotent(self) -> None:
        """Test that database initialization is idempotent."""
        # Create database
        db = self.create_test_privacy_db()

        # Insert some test data
        db.execute("INSERT INTO accounts (account_id, plugin_id, display_name) VALUES (?, ?, ?)",
                   ("test-account", "test-plugin", "Test Account"))
        db.commit()

        # Count initial records
        initial_count = len(db.fetch_all("SELECT * FROM accounts"))

        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

            # Database should be unchanged
            current_count = len(db.fetch_all("SELECT * FROM accounts"))
            assert current_count == initial_count

    def test_migration_with_database_validation(self) -> None:
        """Test that migration validates database state consistently."""
        # Initialize databases
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times with validation
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

            # Validate cutover manager state
            self.assert_cutover_state_valid()

            # Add a validation result
            self.cutover_manager.add_validation_result(f"validation_test_{i}", True)

        # All validation results should be preserved
        validation_results = self.cutover_manager.get_validation_results()
        assert len(validation_results) == 3
        assert all(r["passed"] for r in validation_results.values())


class TestIdempotencyReport(MigrationSmokeTestCase):
    """Test that idempotency is properly reported."""

    def test_migration_repeat_accumulates_results(self) -> None:
        """Test that repeated migrations accumulate results in report."""
        # Create migrator
        migrator = MockMigrator(self.context, should_fail=False)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

        # Check report
        report = migrator.get_report()
        assert report is not None
        assert len(report.results) == 3
        assert report.status == MigrationStatus.COMPLETED

    def test_migration_repeat_with_warnings(self) -> None:
        """Test that repeated migrations with warnings are handled properly."""
        # Create migrator with warnings
        migrator = MockMigrator(self.context, should_fail=False, should_have_warnings=True)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True

        # Check report warnings
        report = migrator.get_report()
        assert report is not None
        assert len(report.warnings) == 3  # Warnings accumulate

    def test_migration_failure_accumulation(self) -> None:
        """Test that failed migrations accumulate in report."""
        # Create failing migrator
        migrator = MockMigrator(self.context, should_fail=True)

        # Execute multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is False

        # Check report
        report = migrator.get_report()
        assert report is not None
        assert len(report.results) == 3
        assert all(not r.success for r in report.results.values())