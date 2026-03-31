"""Tests for cutover functionality and state management."""

import json
import tempfile
from pathlib import Path
from typing import Any, Dict, List

import pytest

from src.main.migration.base import MigrationPhase, MigrationStatus, MigrationResult, CutoverManager
from src.test.unit.test_migration_smoke.base import MigrationSmokeTestCase


class TestCutoverStateManagement(MigrationSmokeTestCase):
    """Test cutover state management."""

    def test_initial_cutover_state(self) -> None:
        """Test initial cutover state is correct."""
        phase = self.cutover_manager.get_phase()
        assert phase == MigrationPhase.CP_0_BRIDGE_BEFORE

        assert not self.cutover_manager.is_cutover_performed()

        # Check initial state file
        state_file = self.cutover_manager.state_file
        assert state_file.exists()
        state_data = json.loads(state_file.read_text(encoding="utf-8"))
        assert state_data["phase"] == MigrationPhase.CP_0_BRIDGE_BEFORE.value
        assert state_data["cutover_performed"] is False

    def test_phase_transition(self) -> None:
        """Test phase transitions work correctly."""
        # Test CP-0 to CP-1
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE

        # Test CP-1 to CP-2
        self.cutover_manager.set_phase(MigrationPhase.CP_2_CUTOVER_OBSERVED)
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

    def test_cutover_mark_performed(self) -> None:
        """Test marking cutover as performed."""
        # Perform cutover
        result = self.cutover_manager.perform_cutover("Test cutover reason")

        # Verify result
        assert result["status"] == "success"
        assert result["reason"] == "Test cutover reason"
        assert "timestamp" in result

        # Verify state
        assert self.cutover_manager.is_cutover_performed()
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

        # Check state file
        state_data = json.loads(self.cutover_manager.state_file.read_text(encoding="utf-8"))
        assert state_data["cutover_performed"] is True
        assert state_data["cutover_reason"] == "Test cutover reason"
        assert state_data["phase"] == MigrationPhase.CP_2_CUTOVER_OBSERVED.value

    def test_cutover_rollback(self) -> None:
        """Test cutover rollback functionality."""
        # First perform cutover
        self.cutover_manager.perform_cutover("Test reason")
        assert self.cutover_manager.is_cutover_performed()

        # Then rollback
        rollback_result = self.cutover_manager.rollback_cutover("Test rollback reason")

        # Verify rollback result
        assert rollback_result["status"] == "success"
        assert rollback_result["reason"] == "Test rollback reason"

        # Verify state
        assert not self.cutover_manager.is_cutover_performed()
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE

        # Check state file
        state_data = json.loads(self.cutover_manager.state_file.read_text(encoding="utf-8"))
        assert state_data["cutover_performed"] is False
        assert state_data["cutover_timestamp"] is None

    def test_cutover_without_reason(self) -> None:
        """Test cutover without specifying reason."""
        result = self.cutover_manager.perform_cutover("")

        assert result["status"] == "success"
        assert result["reason"] == ""
        assert self.cutover_manager.is_cutover_performed()

    def test_rollback_without_cutover(self) -> None:
        """Test rollback when no cutover has been performed."""
        with pytest.raises(RuntimeError, match="No cutover to rollback"):
            self.cutover_manager.rollback_cutover("Test reason")

        # Should remain in initial state
        assert not self.cutover_manager.is_cutover_performed()
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE


class TestCutoverValidation(MigrationSmokeTestCase):
    """Test cutover validation functionality."""

    def test_validation_results_storage(self) -> None:
        """Test storing and retrieving validation results."""
        # Add validation results
        self.cutover_manager.add_validation_result("check1", True, {"detail": "pass"})
        self.cutover_manager.add_validation_result("check2", False, {"error": "fail"})

        # Retrieve results
        results = self.cutover_manager.get_validation_results()

        assert "check1" in results
        assert results["check1"]["passed"] is True
        assert results["check1"]["details"]["detail"] == "pass"
        assert "timestamp" in results["check1"]

        assert "check2" in results
        assert results["check2"]["passed"] is False
        assert results["check2"]["details"]["error"] == "fail"

    def test_cutover_with_validation(self) -> None:
        """Test cutover with validation function."""
        validation_called = False

        def validator() -> bool:
            nonlocal validation_called
            validation_called = True
            return True

        # Perform cutover with validation
        result = self.cutover_manager.perform_cutover("Test", validator)

        assert validation_called is True
        assert result["status"] == "success"
        assert self.cutover_manager.is_cutover_performed()

    def test_cutover_with_failed_validation(self) -> None:
        """Test cutover with failing validation."""
        def validator() -> bool:
            return False

        # Should raise exception
        with pytest.raises(RuntimeError, match="Cutover validation failed"):
            self.cutover_manager.perform_cutover("Test", validator)

        # State should not have changed
        assert not self.cutover_manager.is_cutover_performed()

    def test_prerequisites_validation(self) -> None:
        """Test cutover prerequisites validation."""
        # Test with no databases
        passed, warnings = self.cutover_manager.validate_cutover_prerequisites()

        assert passed is False
        assert len(warnings) > 0
        assert any("Privacy database" in w for w in warnings)
        assert any("System runtime database" in w for w in warnings)
        assert any("Runtime database" in w for w in warnings)

    def test_prerequisites_with_databases(self) -> None:
        """Test prerequisites validation with databases."""
        # Initialize databases
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        # Test prerequisites
        passed, warnings = self.cutover_manager.validate_cutover_prerequisites()

        assert passed is True
        assert len(warnings) == 0

    def test_prerequisites_with_config(self) -> None:
        """Test prerequisites validation with config directory."""
        # Create config directory
        config_dir = self.temp_dir / "res" / "config"
        config_dir.mkdir(parents=True, exist_ok=True)

        # Test prerequisites
        passed, warnings = self.cutover_manager.validate_cutover_prerequisites()

        # Should still fail due to missing databases
        assert passed is False


class TestCutoverPersistence(MigrationSmokeTestCase):
    """Test cutover state persistence."""

    def test_state_file_persistence(self) -> None:
        """Test that state is persisted correctly to file."""
        # Perform operations
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        self.cutover_manager.add_validation_result("test", True)
        self.cutover_manager.perform_cutover("Test reason")

        # Create new manager with same context
        new_manager = CutoverManager(self.context)

        # State should be loaded
        assert new_manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED
        assert new_manager.is_cutover_performed()
        assert "test" in new_manager.get_validation_results()

    def test_state_file_corruption_handling(self) -> None:
        """Test handling of corrupted state file."""
        # Create invalid state file
        with open(self.cutover_manager.state_file, "w", encoding="utf-8") as f:
            f.write("invalid json")

        # Create new manager - should handle gracefully
        new_manager = CutoverManager(self.context)

        # Should be in initial state
        assert new_manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE
        assert not new_manager.is_cutover_performed()

    def test_multiple_cutover_operations(self) -> None:
        """Test multiple cutover/rollback cycles."""
        # First cycle
        self.cutover_manager.perform_cutover("First reason")
        self.cutover_manager.rollback_cutover("First rollback")

        # Second cycle
        self.cutover_manager.perform_cutover("Second reason")
        self.cutover_manager.rollback_cutover("Second rollback")

        # Verify state
        assert not self.cutover_manager.is_cutover_performed()
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE


class TestCutoverIntegration(MigrationSmokeTestCase):
    """Test cutover integration with other components."""

    def test_cutover_with_migration_phase(self) -> None:
        """Test cutover behavior across migration phases."""
        # Start in CP-0
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE

        # Move to CP-1
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE

        # Perform cutover - should move to CP-2
        self.cutover_manager.perform_cutover("Test cutover")
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

    def test_cutover_validation_chain(self) -> None:
        """Test chain of validations before cutover."""
        # Initialize required components
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        validation_results = {}

        # Add multiple validation results
        for i in range(3):
            passed = i % 2 == 0  # Alternate between pass and fail
            validation_results[f"validation_{i}"] = passed
            self.cutover_manager.add_validation_result(f"validation_{i}", passed)

        # Check final validation state
        all_results = self.cutover_manager.get_validation_results()
        assert len(all_results) == 3
        for i, name in enumerate(validation_results):
            assert all_results[f"validation_{i}"]["passed"] == validation_results[f"validation_{i}"]

        # Should be able to perform cutover (all validations pass or don't block)
        self.cutover_manager.perform_cutover("Test cutover after validations")
        assert self.cutover_manager.is_cutover_performed()

    def test_cutover_with_warning_accumulation(self) -> None:
        """Test that warnings accumulate during cutover process."""
        # Add warnings through validation failures
        self.cutover_manager.add_validation_result("warning1", False, {"severity": "warning"})
        self.cutover_manager.add_validation_result("warning2", False, {"severity": "warning"})

        warnings = self.cutover_manager.get_validation_results()
        assert len(warnings) == 2
        assert all(not w["passed"] for w in warnings.values())

        # Can still perform cutover
        self.cutover_manager.perform_cutover("Test with warnings")
        assert self.cutover_manager.is_cutover_performed()