"""Base classes for migration smoke tests."""

import json
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest

from src.main.migration.base import (
    MigrationPhase,
    MigrationStatus,
    MigrationResult,
    MigrationReport,
    MigrationContext,
    CutoverManager,
    BaseMigrator,
)
from src.main.infra.db import SQLiteDatabase


class MigrationSmokeTestCase:
    """Base class for migration smoke tests."""

    def setup_method(self) -> None:
        """Set up test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.context = MigrationContext.create(self.temp_dir)

        # Initialize test databases
        self.privacy_db = None
        self.system_runtime_db = None
        self.runtime_db = None

        # Initialize cutover manager
        self.cutover_manager = CutoverManager(self.context)

    def teardown_method(self) -> None:
        """Clean up test environment."""
        # Clean up temp directory
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def create_test_privacy_db(self) -> SQLiteDatabase:
        """Create a test privacy database."""
        from src.main.infra.migration import initialize_privacy_db
        db_path = self.temp_dir / "test_privacy.db"
        self.privacy_db = initialize_privacy_db(db_path)
        self.context.privacy_db = self.privacy_db
        return self.privacy_db

    def create_test_system_runtime_db(self) -> SQLiteDatabase:
        """Create a test system runtime database."""
        from src.main.infra.migration import initialize_system_runtime_db
        db_path = self.temp_dir / "test_system_runtime.db"
        self.system_runtime_db = initialize_system_runtime_db(db_path)
        self.context.system_runtime_db = self.system_runtime_db
        return self.system_runtime_db

    def create_test_runtime_db(self) -> SQLiteDatabase:
        """Create a test runtime database."""
        from src.main.infra.migration import initialize_runtime_db
        db_path = self.temp_dir / "test_runtime.db"
        self.runtime_db = initialize_runtime_db(db_path)
        self.context.runtime_db = self.runtime_db
        return self.runtime_db

    def create_legacy_accounts_json(self, accounts_data: Dict[str, Any]) -> Path:
        """Create a legacy accounts.json file for testing."""
        accounts_path = self.temp_dir / "runtime" / "accounts.json"
        accounts_path.parent.mkdir(parents=True, exist_ok=True)

        with open(accounts_path, "w", encoding="utf-8") as f:
            json.dump(accounts_data, f, ensure_ascii=False, indent=2)

        return accounts_path

    def create_legacy_platform_config(self, config_data: Dict[str, Any]) -> Path:
        """Create a legacy platform_config.json file for testing."""
        config_path = self.temp_dir / "runtime" / "platform_config.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)

        return config_path

    def assert_migration_report_valid(self, report: MigrationReport) -> None:
        """Assert that a migration report is valid."""
        assert report.phase is not None
        assert report.status is not None
        assert report.timestamp is not None
        assert isinstance(report.results, dict)
        assert isinstance(report.warnings, list)

    def assert_cutover_state_valid(self) -> None:
        """Assert that cutover state is valid."""
        assert self.cutover_manager is not None
        phase = self.cutover_manager.get_phase()
        assert isinstance(phase, MigrationPhase)

    def assert_validation_results_contain(self, check_name: str, expected_passed: bool) -> None:
        """Assert validation results contain a specific check."""
        results = self.cutover_manager.get_validation_results()
        assert check_name in results
        assert results[check_name]["passed"] is expected_passed


class MockMigrator(BaseMigrator):
    """Mock migrator for testing migration smoke tests."""

    def __init__(self, context: MigrationContext, dry_run: bool = False,
                 should_fail: bool = False, should_have_warnings: bool = False):
        super().__init__(context, dry_run)
        self.should_fail = should_fail
        self.should_have_warnings = should_have_warnings
        self.migration_called = False
        self.rollback_called = False

    def get_name(self) -> str:
        return "MockMigrator"

    def migrate(self) -> MigrationResult:
        self.migration_called = True

        if self.should_fail:
            return MigrationResult(
                success=False,
                message="Mock migration failed",
                error="Test error"
            )

        # Create mock report
        report = self._create_report(
            phase=MigrationPhase.CP_1_BRIDGE_ACTIVE,
            status=MigrationStatus.COMPLETED
        )

        if self.should_have_warnings:
            report.warnings = ["Mock warning message"]

        self._report = report

        return MigrationResult(
            success=True,
            message="Mock migration completed"
        )

    def rollback(self) -> MigrationResult:
        self.rollback_called = True

        return MigrationResult(
            success=True,
            message="Mock rollback completed"
        )


class DryRunMigrator(MockMigrator):
    """Migrator that simulates dry-run behavior."""

    def __init__(self, context: MigrationContext, has_changes: bool = True):
        super().__init__(context, dry_run=True)
        self.has_changes = has_changes
        self.changes_detected = False

    def migrate(self) -> MigrationResult:
        # Simulate detecting changes in dry-run mode
        self.changes_detected = self.has_changes

        if self.should_fail:
            return MigrationResult(
                success=False,
                message="Dry-run failed",
                error="Test error"
            )

        return MigrationResult(
            success=True,
            message=f"Dry-run completed, changes detected: {self.changes_detected}",
            details={"changes_detected": self.changes_detected}
        )