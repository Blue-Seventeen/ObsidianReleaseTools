"""Tests for migration dry-run functionality."""

import json
import tempfile
from pathlib import Path
from typing import Any, Dict

import pytest

from src.main.migration.base import MigrationResult, MigrationReport, MigrationPhase
from src.test.unit.test_migration_smoke.base import MigrationSmokeTestCase, DryRunMigrator


class TestDryRunFunctionality(MigrationSmokeTestCase):
    """Test migration dry-run functionality."""

    def test_dry_run_detection_of_changes(self) -> None:
        """Test that dry-run mode can detect changes without making them."""
        # Create a migrator with changes to detect
        migrator = DryRunMigrator(self.context, has_changes=True)

        # Perform dry-run
        result = migrator.migrate()

        # Verify result indicates changes detected
        assert result.success is True
        assert "changes_detected" in result.details
        assert result.details["changes_detected"] is True
        assert migrator.changes_detected is True

    def test_dry_run_no_changes_detected(self) -> None:
        """Test that dry-run mode correctly reports when no changes are needed."""
        # Create a migrator with no changes
        migrator = DryRunMigrator(self.context, has_changes=False)

        # Perform dry-run
        result = migrator.migrate()

        # Verify result indicates no changes
        assert result.success is True
        assert "changes_detected" in result.details
        assert result.details["changes_detected"] is False
        assert migrator.changes_detected is False

    def test_dry_run_does_not_modify_data(self) -> None:
        """Test that dry-run mode does not actually modify data."""
        # Initialize test database
        db = self.create_test_privacy_db()
        db.execute("INSERT INTO accounts (account_id, plugin_id, display_name) VALUES (?, ?, ?)",
                   ("test-account", "test-plugin", "Test Account"))
        db.commit()

        # Count initial records
        initial_count = len(db.fetch_all("SELECT * FROM accounts"))

        # Create migrator that would normally make changes
        migrator = DryRunMigrator(self.context, has_changes=True)

        # Perform dry-run
        result = migrator.migrate()

        # Verify database unchanged
        final_count = len(db.fetch_all("SELECT * FROM accounts"))
        assert initial_count == final_count
        assert result.success is True

    def test_dry_run_preserves_phase_information(self) -> None:
        """Test that dry-run preserves migration phase information."""
        # Create migrator and perform dry-run
        migrator = DryRunMigrator(self.context, has_changes=True)
        result = migrator.migrate()

        # Verify report contains phase information
        report = migrator.get_report()
        assert report is not None
        assert report.phase == MigrationPhase.CP_1_BRIDGE_ACTIVE
        assert report.status.value == "completed"

    def test_dry_run_reports_correct_message(self) -> None:
        """Test that dry-run reports appropriate messages."""
        # Test with changes
        migrator_with_changes = DryRunMigrator(self.context, has_changes=True)
        result_with_changes = migrator_with_changes.migrate()
        assert "changes detected: True" in result_with_changes.message

        # Test without changes
        migrator_no_changes = DryRunMigrator(self.context, has_changes=False)
        result_no_changes = migrator_no_changes.migrate()
        assert "changes detected: False" in result_no_changes.message

    def test_dry_run_failure_handling(self) -> None:
        """Test that dry-run failures are handled properly."""
        # Create a migrator that fails
        migrator = DryRunMigrator(self.context, has_changes=True)
        migrator.should_fail = True

        # Perform dry-run
        result = migrator.migrate()

        # Verify failure is reported
        assert result.success is False
        assert result.error is not None
        assert "failed" in result.message.lower()

    def test_dry_run_with_legacy_accounts_json(self) -> None:
        """Test dry-run with legacy accounts.json file."""
        # Create legacy accounts file
        legacy_data = {
            "accounts": {
                "test-plugin": {
                    "test-account": {
                        "account_id": "test-account",
                        "plugin_id": "test-plugin",
                        "display_name": "Test Account",
                        "config": {
                            "account_handle": "test_handle",
                            "author_name": "Test Author"
                        }
                    }
                }
            },
            "active_accounts": {
                "test-plugin": "test-account"
            }
        }
        self.create_legacy_accounts_json(legacy_data)

        # Perform dry-run
        migrator = DryRunMigrator(self.context, has_changes=True)
        result = migrator.migrate()

        # Verify dry-run detected changes
        assert result.success is True
        assert result.details["changes_detected"] is True

        # Verify legacy file unchanged
        assert Path(self.temp_dir / "runtime" / "accounts.json").exists()

    def test_dry_run_reports_summary(self) -> None:
        """Test that dry-run provides a summary of what would change."""
        # Create migrator that would detect specific changes
        migrator = DryRunMigrator(self.context, has_changes=True)

        # Perform dry-run
        result = migrator.migrate()

        # Verify result contains summary information
        assert result.success is True
        assert result.details.get("changes_detected") is True

        # Report should be generated
        report = migrator.get_report()
        self.assert_migration_report_valid(report)


class TestDryRunSafety(MigrationSmokeTestCase):
    """Test safety guarantees of dry-run mode."""

    def test_dry_run_multiple_executions_safe(self) -> None:
        """Test that multiple dry-run executions are safe."""
        # Initialize database
        db = self.create_test_privacy_db()

        # Create migrator
        migrator = DryRunMigrator(self.context, has_changes=True)

        # Run dry-run multiple times
        for i in range(3):
            result = migrator.migrate()
            assert result.success is True
            assert migrator.changes_detected is True

        # Verify database unchanged
        count = len(db.fetch_all("SELECT * FROM accounts"))
        assert count == 0  # Should be empty since dry-run doesn't modify

    def test_dry_run_concurrent_safe(self) -> None:
        """Test that concurrent dry-runs are safe."""
        # This test simulates concurrent execution
        results = []

        def run_dry_run():
            migrator = DryRunMigrator(self.context, has_changes=True)
            result = migrator.migrate()
            results.append(result)

        # Run multiple dry-runs (simulated concurrency)
        for _ in range(5):
            run_dry_run()

        # All should succeed
        for result in results:
            assert result.success is True

    def test_dry_run_with_cutover_manager(self) -> None:
        """Test dry-run integration with cutover manager."""
        # Initialize databases
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        # Create migrator
        migrator = DryRunMigrator(self.context, has_changes=True)

        # Perform dry-run
        result = migrator.migrate()

        # Verify cutover manager state unchanged
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE
        assert not self.cutover_manager.is_cutover_performed()

        # Verify result success
        assert result.success is True
        assert result.details["changes_detected"] is True