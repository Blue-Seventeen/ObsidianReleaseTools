"""Integration tests for migration components and end-to-end workflows."""

import json
import tempfile
from pathlib import Path
from typing import Any, Dict

import pytest

from src.main.migration.base import MigrationPhase, MigrationStatus, CutoverManager
from src.main.repo_context.context import RepoContext
from src.main.repo_context.selector import get_selector, reset_selector
from src.test.unit.test_migration_smoke.base import MigrationSmokeTestCase


class TestMigrationEndToEndWorkflow(MigrationSmokeTestCase):
    """Test complete migration workflow from start to finish."""

    def setup_method(self) -> None:
        """Set up test environment."""
        super().setup_method()
        reset_selector()

    def teardown_method(self) -> None:
        """Clean up and reset selector."""
        reset_selector()

    def test_complete_migration_workflow(self) -> None:
        """Test complete migration workflow: legacy -> cutover -> active."""
        # Phase 1: Initial state (CP-0)
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE
        assert not self.cutover_manager.is_cutover_performed()

        # Create legacy files
        legacy_accounts = {
            "accounts": {
                "test-plugin": {
                    "test-account": {
                        "account_id": "test-account",
                        "plugin_id": "test-plugin",
                        "display_name": "Test Account",
                        "config": {"account_handle": "test_handle"}
                    }
                }
            },
            "active_accounts": {"test-plugin": "test-account"}
        }
        self.create_legacy_accounts_json(legacy_accounts)

        legacy_config = {
            "marker_name": "test-marker",
            "vault_path": "/test/vault",
            "runtime_path": "/test/runtime"
        }
        self.create_legacy_platform_config(legacy_config)

        # Phase 2: Bridge phase (CP-1)
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)

        # Create config directory (required by validate_cutover_prerequisites)
        config_dir = self.temp_dir / "res" / "config"
        config_dir.mkdir(parents=True, exist_ok=True)

        # Initialize databases
        privacy_db = self.create_test_privacy_db()
        system_runtime_db = self.create_test_system_runtime_db()
        runtime_db = self.create_test_runtime_db()

        # Create repository context
        repo_path = self.temp_dir / "test_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "test-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        # Verify everything is set up
        assert selector.is_context_active()
        assert privacy_db is not None
        assert system_runtime_db is not None
        assert runtime_db is not None

        # Phase 3: Perform cutover (CP-2)
        # Validate prerequisites
        passed, warnings = self.cutover_manager.validate_cutover_prerequisites()
        assert passed is True
        assert len(warnings) == 0

        # Add validation results
        self.cutover_manager.add_validation_result("accounts_migration", True)
        self.cutover_manager.add_validation_result("runtime_db_ready", True)
        self.cutover_manager.add_validation_result("repo_context_active", True)

        # Perform cutover
        cutover_result = self.cutover_manager.perform_cutover("Test migration cutover")
        assert cutover_result["status"] == "success"
        assert self.cutover_manager.is_cutover_performed()
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

        # Verify cutover state
        state_data = json.loads(self.cutover_manager.state_file.read_text(encoding="utf-8"))
        assert state_data["cutover_performed"] is True
        assert state_data["cutover_reason"] == "Test migration cutover"
        assert len(state_data["validation_results"]) == 3

        # Test rollback functionality
        rollback_result = self.cutover_manager.rollback_cutover("Test rollback")
        assert rollback_result["status"] == "success"
        assert not self.cutover_manager.is_cutover_performed()
        assert self.cutover_manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE

    def test_migration_with_runtime_db_operations(self) -> None:
        """Test migration workflow with actual runtime database operations."""
        # Set up environment
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)

        # Initialize databases
        privacy_db = self.create_test_privacy_db()
        system_runtime_db = self.create_test_system_runtime_db()
        runtime_db = self.create_test_runtime_db()

        # Insert test data
        import datetime
        now = datetime.datetime.now().isoformat()
        privacy_db.execute("""
            INSERT INTO accounts (account_id, plugin_id, platform_id, display_name, is_default, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("test-account", "test-plugin", "test-plugin", "Test Account", 1, now, now))

        system_runtime_db.execute("""
            INSERT INTO app_runtime_state (service_name, instance_id, status_code, started_at, last_heartbeat_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ("test_service", "instance_1", "running", now, now, now))

        # Create repository context
        repo_path = self.temp_dir / "test_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "test-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        # Verify data integrity before cutover
        accounts = privacy_db.fetch_all("SELECT * FROM accounts")
        assert len(accounts) == 1
        assert accounts[0]["account_id"] == "test-account"

        runtime_states = system_runtime_db.fetch_all("SELECT * FROM app_runtime_state")
        assert len(runtime_states) == 1
        assert runtime_states[0]["service_name"] == "test_service"

        # Perform cutover
        self.cutover_manager.perform_cutover("Database migration test")

        # Verify selector still works after cutover
        assert selector.is_context_active()
        assert selector.get_runtime_db_path() == str(runtime_path / "runtime.db")

        # Verify data integrity preserved
        accounts = privacy_db.fetch_all("SELECT * FROM accounts")
        assert len(accounts) == 1
        runtime_states = system_runtime_db.fetch_all("SELECT * FROM app_runtime_state")
        assert len(runtime_states) == 1

    def test_migration_error_handling(self) -> None:
        """Test error handling during migration workflow."""
        # Try to perform cutover without prerequisites
        with pytest.raises(RuntimeError, match="Cutover validation failed"):
            self.cutover_manager.perform_cutover("Should fail", lambda: self.cutover_manager.validate_cutover_prerequisites()[0])

        # Initialize some but not all databases
        self.create_test_privacy_db()
        # Missing system_runtime_db and runtime_db

        # Should still fail
        passed, warnings = self.cutover_manager.validate_cutover_prerequisites()
        assert passed is False
        assert len(warnings) > 0

        # Cannot perform cutover
        with pytest.raises(RuntimeError, match="Cutover validation failed"):
            self.cutover_manager.perform_cutover("Should still fail", lambda: self.cutover_manager.validate_cutover_prerequisites()[0])

    def test_migration_concurrent_access(self) -> None:
        """Test migration behavior with concurrent access patterns."""
        import threading
        import time

        # Set up environment
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        # Create repository context
        repo_path = self.temp_dir / "concurrent_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "concurrent-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        results = []

        def worker(worker_id: int) -> None:
            """Worker function simulating concurrent access."""
            try:
                # Access repository context
                repo_info = selector.get_context().to_dict()
                assert repo_info["repo_id"] == "concurrent-repo-id"

                # Get runtime db path
                db_path = selector.get_runtime_db_path()
                assert db_path == str(runtime_path / "runtime.db")

                # Simulate some work
                time.sleep(0.1)

                results.append(f"worker_{worker_id}_success")

            except Exception as e:
                results.append(f"worker_{worker_id}_error: {e}")

        # Create multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=worker, args=(i,))
            threads.append(thread)
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        # Verify all operations succeeded
        assert len(results) == 5
        assert all("success" in result for result in results)

        # Perform cutover after concurrent access
        self.cutover_manager.perform_cutover("Concurrent access test")
        assert self.cutover_manager.is_cutover_performed()


class TestMigrationWithComponents(MigrationSmokeTestCase):
    """Test migration integration with other platform components."""

    def setup_method(self) -> None:
        """Set up test environment."""
        super().setup_method()
        reset_selector()

    def teardown_method(self) -> None:
        """Clean up and reset selector."""
        reset_selector()

    def test_migration_with_platform_services(self) -> None:
        """Test migration with platform services integration."""
        from src.main.services import build_platform_services

        # Set up environment
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)

        # Build services with databases
        services = build_platform_services(
            self.temp_dir,
            enable_databases=True
        )

        # Verify services are initialized
        assert services.config is not None
        # Note: privacy_db is per-vault and initialized on-demand, so it's None here
        # assert services.privacy_db is not None
        assert services.system_runtime_db is not None
        assert services.runtime_db is not None
        assert services.plugin_manager is not None
        assert services.publish is not None  # Note: 'publish' not 'publish_service'

        # Create repository context
        repo_path = self.temp_dir / "service_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "service-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        # Verify selector works with services
        assert selector.is_context_active()
        assert selector.get_runtime_db_path() == str(runtime_path / "runtime.db")

        # Perform cutover
        self.cutover_manager.perform_cutover("Platform services integration test")
        assert self.cutover_manager.is_cutover_performed()

    def test_migration_with_plugin_manager(self) -> None:
        """Test migration with plugin manager integration."""
        from src.main.plugin_manager.service import PluginManagerService
        from pathlib import Path

        # Set up environment
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        # Create plugin directory
        plugins_dir = self.temp_dir / "plugins"
        plugins_dir.mkdir()

        # Create mock plugin
        plugin_dir = plugins_dir / "test-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "manifest.json").write_text(
            '{"id": "test-plugin", "name": "Test Plugin", "version": "1.0.0"}'
        )

        # Initialize plugin manager
        plugin_manager = PluginManagerService(
            plugins_root=str(plugins_dir),
            cache_root=self.temp_dir / "cache" / "plugin_manager"
        )

        # Create repository context
        repo_path = self.temp_dir / "plugin_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "plugin-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        # Verify integration works
        assert selector.is_context_active()

        # Perform cutover
        self.cutover_manager.perform_cutover("Plugin manager integration test")
        assert self.cutover_manager.is_cutover_performed()

    def test_migration_with_publish_service(self) -> None:
        """Test migration with publish service integration."""
        from src.main.publish.service import PublishService
        from src.main.plugin_manager.service import PluginManagerService
        from pathlib import Path

        # Set up environment
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        # Create plugin directory
        plugins_dir = self.temp_dir / "plugins"
        plugins_dir.mkdir()

        # Initialize services
        plugin_manager = PluginManagerService(
            plugins_root=str(plugins_dir),
            cache_root=self.temp_dir / "cache" / "plugin_manager"
        )
        publish_service = PublishService(plugin_manager)

        # Create repository context
        repo_path = self.temp_dir / "publish_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "publish-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        # Verify publish service can access repository context
        from src.main.repo_context.accessor import publish_accessor
        db_path = publish_accessor.get_runtime_db_path()
        assert db_path == str(runtime_path / "runtime.db")

        # Perform cutover
        self.cutover_manager.perform_cutover("Publish service integration test")
        assert self.cutover_manager.is_cutover_performed()


class TestMigrationStateRecovery(MigrationSmokeTestCase):
    """Test migration state recovery after restarts."""

    def test_state_recovery_after_restart(self) -> None:
        """Test that migration state can be recovered after restart."""
        # Set up and perform cutover
        self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        self.create_test_privacy_db()
        self.create_test_system_runtime_db()
        self.create_test_runtime_db()

        repo_path = self.temp_dir / "recovery_repo"
        repo_path.mkdir()
        runtime_path = repo_path / ".hack3rxPublisher"
        runtime_path.mkdir()

        context = RepoContext.from_explicit(repo_path, "recovery-repo-id")
        selector = get_selector()
        selector.set_active_context(context)

        self.cutover_manager.perform_cutover("Recovery test")
        assert self.cutover_manager.is_cutover_performed()

        # Save some validation results
        self.cutover_manager.add_validation_result("recovery_check1", True)
        self.cutover_manager.add_validation_result("recovery_check2", False)

        # Simulate restart by creating new manager
        new_manager = CutoverManager(self.context)
        new_selector = get_selector()

        # Verify state is recovered
        assert new_manager.is_cutover_performed()
        assert new_manager.get_phase() == MigrationPhase.CP_2_CUTOVER_OBSERVED

        # Verify selector state is recovered
        assert new_selector.is_context_active()
        recovered_context = new_selector.get_context()
        assert recovered_context.repo_id == "recovery-repo-id"
        assert recovered_context.repo_root == str(repo_path)

        # Verify validation results are recovered
        validation_results = new_manager.get_validation_results()
        assert len(validation_results) == 2
        assert validation_results["recovery_check1"]["passed"] is True
        assert validation_results["recovery_check2"]["passed"] is False

    def test_partial_state_recovery(self) -> None:
        """Test recovery from partial/corrupted state."""
        # Create corrupted state file
        state_file = self.cutover_manager.state_file
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text("corrupted content")

        # Create new manager - should handle gracefully
        new_manager = CutoverManager(self.context)

        # Should be in initial state
        assert new_manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE
        assert not new_manager.is_cutover_performed()

        # Can proceed normally
        new_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)
        assert new_manager.get_phase() == MigrationPhase.CP_1_BRIDGE_ACTIVE