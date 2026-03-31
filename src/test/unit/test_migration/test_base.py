"""Tests for migration base classes and utilities."""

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
    BaseMigrator,
)


class TestMigrationPhase:
    """Test MigrationPhase enum."""

    def test_phase_values(self):
        """Test phase enum values."""
        assert MigrationPhase.CP_0_BRIDGE_BEFORE.value == "CP-0: 桥接前"
        assert MigrationPhase.CP_1_BRIDGE_ACTIVE.value == "CP-1: 桥接期"
        assert MigrationPhase.CP_2_CUTOVER_OBSERVED.value == "CP-2: cutover后观察期"


class TestMigrationStatus:
    """Test MigrationStatus enum."""

    def test_status_values(self):
        """Test status enum values."""
        assert MigrationStatus.NOT_STARTED.value == "not_started"
        assert MigrationStatus.IN_PROGRESS.value == "in_progress"
        assert MigrationStatus.COMPLETED.value == "completed"
        assert MigrationStatus.FAILED.value == "failed"
        assert MigrationStatus.ROLLED_BACK.value == "rolled_back"


class TestMigrationResult:
    """Test MigrationResult dataclass."""

    def test_result_creation(self):
        """Test creating migration result."""
        result = MigrationResult(
            success=True,
            message="Test message",
            details={"key": "value"}
        )

        assert result.success is True
        assert result.message == "Test message"
        assert result.details == {"key": "value"}
        assert result.error is None
        assert result.timestamp  # Check timestamp is not empty
        assert len(result.timestamp) > 0  # Check timestamp has content

    def test_result_with_error(self):
        """Test result with error."""
        result = MigrationResult(
            success=False,
            message="Failed",
            error="Test error"
        )

        assert result.success is False
        assert result.error == "Test error"


class TestMigrationReport:
    """Test MigrationReport dataclass."""

    def test_report_creation(self):
        """Test creating migration report."""
        report = MigrationReport(
            phase=MigrationPhase.CP_1_BRIDGE_ACTIVE,
            status=MigrationStatus.COMPLETED,
            timestamp="2026-03-29T00:00:00Z"
        )

        assert report.phase == MigrationPhase.CP_1_BRIDGE_ACTIVE
        assert report.status == MigrationStatus.COMPLETED
        assert report.results == {}
        assert report.warnings == []

    def test_report_to_dict(self):
        """Test report serialization to dict."""
        result = MigrationResult(success=True, message="Test")
        report = MigrationReport(
            phase=MigrationPhase.CP_1_BRIDGE_ACTIVE,
            status=MigrationStatus.COMPLETED,
            timestamp="2026-03-29T00:00:00Z",
            results={"test": result}
        )

        report_dict = report.to_dict()
        assert report_dict["phase"] == MigrationPhase.CP_1_BRIDGE_ACTIVE.value
        assert report_dict["status"] == MigrationStatus.COMPLETED.value
        assert "test" in report_dict["results"]

    def test_report_save(self):
        """Test saving report to file."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            report = MigrationReport(
                phase=MigrationPhase.CP_1_BRIDGE_ACTIVE,
                status=MigrationStatus.COMPLETED,
                timestamp="2026-03-29T00:00:00Z"
            )

            file_path = Path(tmp_dir) / "test_report.json"
            report.save(file_path)

            assert file_path.exists()
            saved_data = json.loads(file_path.read_text(encoding="utf-8"))
            assert saved_data["phase"] == MigrationPhase.CP_1_BRIDGE_ACTIVE.value


class TestMigrationContext:
    """Test MigrationContext class."""

    @patch("src.main.migration.base.get_resource_root")
    @patch("src.main.migration.base.get_project_root")
    def test_context_creation(self, mock_get_project_root, mock_get_resource_root):
        """Test migration context creation."""
        mock_root = Path("/test")
        mock_resource = Path("/test/res")

        mock_get_project_root.return_value = mock_root
        mock_get_resource_root.return_value = mock_resource

        context = MigrationContext.create(mock_root)

        assert context.root_path == mock_root
        assert context.resource_root == mock_resource
        assert context.privacy_db is None
        assert context.migration_dir == mock_root / "res" / "metadata" / "migration"

    def test_context_attributes(self):
        """Test context attributes."""
        root = Path("/test")
        resource = Path("/test/res")

        context = MigrationContext(root_path=root, resource_root=resource)

        assert context.root_path == root
        assert context.resource_root == resource
        assert context.migration_dir == root / "res" / "metadata" / "migration"


class TestCutoverManager:
    """Test CutoverManager class."""

    def test_cutover_manager_creation(self):
        """Test cutover manager creation."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            context = MigrationContext.create(Path(tmp_dir))
            manager = CutoverManager(context)

            # Should load initial state
            assert manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE
            assert not manager.is_cutover_performed()

    def test_phase_management(self):
        """Test phase management."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            context = MigrationContext.create(Path(tmp_dir))
            manager = CutoverManager(context)

            # Change phase
            manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
            assert manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE

            # Change to CP-2
            manager.set_phase(MigrationPhase.CP_2_CUTOVER_OBSERVED)
            assert manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

    def test_cutover_operations(self):
        """Test cutover operations."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            context = MigrationContext.create(Path(tmp_dir))
            manager = CutoverManager(context)

            # Perform cutover
            result = manager.perform_cutover("Test reason")
            assert result["status"] == "success"
            assert manager.is_cutover_performed()

            # Rollback
            rollback_result = manager.rollback_cutover("Test rollback")
            assert rollback_result["status"] == "success"
            assert not manager.is_cutover_performed()

    def test_validation_results(self):
        """Test validation result management."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            context = MigrationContext.create(Path(tmp_dir))
            manager = CutoverManager(context)

            # Add validation result
            manager.add_validation_result("test_check", True)

            results = manager.get_validation_results()
            assert "test_check" in results
            assert results["test_check"]["passed"] is True


class MockMigrator(BaseMigrator):
    """Mock migrator for testing."""

    def get_name(self) -> str:
        return "MockMigrator"

    def migrate(self) -> MigrationResult:
        return MigrationResult(
            success=True,
            message="Mock migration"
        )

    def rollback(self) -> MigrationResult:
        return MigrationResult(
            success=True,
            message="Mock rollback"
        )


class TestBaseMigrator:
    """Test BaseMigrator class."""

    def test_mock_migrator(self):
        """Test mock migrator implementation."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            context = MigrationContext.create(Path(tmp_dir))
            migrator = MockMigrator(context)

            # Test name
            assert migrator.get_name() == "MockMigrator"

            # Test migration
            result = migrator.migrate()
            assert result.success is True
            assert result.message == "Mock migration"

            # Test rollback
            rollback_result = migrator.rollback()
            assert rollback_result.success is True
            assert rollback_result.message == "Mock rollback"


if __name__ == "__main__":
    pytest.main([__file__])