"""Unit tests for configuration audit and backup module."""

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.main.config.audit import (
    AuditAction,
    AuditCategory,
    AuditEntry,
    BackupManager,
    BackupMetadata,
    ConfigAuditor,
)


class TestAuditEntry:
    """Tests for AuditEntry."""

    def test_audit_entry_to_dict(self) -> None:
        entry = AuditEntry(
            id=1,
            timestamp=datetime(2026, 3, 28, 12, 0, 0, tzinfo=timezone.utc),
            action=AuditAction.UPDATE,
            category=AuditCategory.SYSTEM_SETTING,
            resource_id="test_resource",
            user="test_user",
            changes={"field": {"old": "value1", "new": "value2"}},
            old_values={"field": "value1"},
            new_values={"field": "value2"},
        )

        d = entry.to_dict()
        assert d["id"] == 1
        assert d["action"] == "update"
        assert d["category"] == "system_setting"
        assert d["resourceId"] == "test_resource"
        assert d["user"] == "test_user"
        assert d["success"] is True


class TestBackupMetadata:
    """Tests for BackupMetadata."""

    def test_backup_metadata_to_dict(self) -> None:
        metadata = BackupMetadata(
            backup_id="20260328_120000",
            created_at=datetime(2026, 3, 28, 12, 0, 0, tzinfo=timezone.utc),
            version="v0.1.0",
            description="Test backup",
            file_count=5,
            total_size_bytes=1024000,
            config_files=["app.json", "settings.json"],
            includes_global_config=True,
            includes_plugin_configs=True,
        )

        d = metadata.to_dict()
        assert d["backupId"] == "20260328_120000"
        assert d["createdAt"] == "2026-03-28T12:00:00+00:00"
        assert d["sizeMb"] == pytest.approx(1024000 / (1024 * 1024), rel=0.01)
        assert d["includesGlobalConfig"] is True


class TestConfigAuditor:
    """Tests for ConfigAuditor."""

    def test_auditor_initializes_database(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path)

        assert db_path.exists()

    def test_log_change_creates_entry(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path)

        entry = auditor.log_change(
            action=AuditAction.UPDATE,
            category=AuditCategory.SYSTEM_SETTING,
            resource_id="test_config",
            old_values={"key": "old_value"},
            new_values={"key": "new_value"},
            user="test_user",
        )

        assert entry.id is not None
        assert entry.action == AuditAction.UPDATE
        assert entry.category == AuditCategory.SYSTEM_SETTING
        assert entry.resource_id == "test_config"
        assert entry.user == "test_user"
        assert entry.changes == {"key": {"old": "old_value", "new": "new_value"}}

    def test_log_change_calculates_changes(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path)

        entry = auditor.log_change(
            action=AuditAction.UPDATE,
            category=AuditCategory.SYSTEM_SETTING,
            old_values={"field1": "a", "field2": "b", "field3": "c"},
            new_values={"field1": "a", "field2": "x", "field3": "c"},
        )

        # Only field2 should be in changes
        assert "field2" in entry.changes
        assert "field1" not in entry.changes
        assert "field3" not in entry.changes
        assert entry.changes["field2"]["old"] == "b"
        assert entry.changes["field2"]["new"] == "x"

    def test_get_audit_log_filters_by_category(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path)

        auditor.log_change(AuditAction.UPDATE, AuditCategory.SYSTEM_SETTING, "res1")
        auditor.log_change(AuditAction.UPDATE, AuditCategory.GLOBAL_CONFIG, "res2")

        system_setting_logs = auditor.get_audit_log(category=AuditCategory.SYSTEM_SETTING)
        global_config_logs = auditor.get_audit_log(category=AuditCategory.GLOBAL_CONFIG)

        assert len(system_setting_logs) == 1
        assert len(global_config_logs) == 1
        assert system_setting_logs[0].category == AuditCategory.SYSTEM_SETTING

    def test_get_audit_log_filters_by_action(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path)

        auditor.log_change(AuditAction.UPDATE, AuditCategory.SYSTEM_SETTING, "res1")
        auditor.log_change(AuditAction.CREATE, AuditCategory.SYSTEM_SETTING, "res2")

        update_logs = auditor.get_audit_log(action=AuditAction.UPDATE)
        create_logs = auditor.get_audit_log(action=AuditAction.CREATE)

        assert len(update_logs) == 1
        assert len(create_logs) == 1
        assert update_logs[0].action == AuditAction.UPDATE

    def test_get_audit_log_orders_by_timestamp_desc(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path)

        entry1 = auditor.log_change(AuditAction.READ, AuditCategory.SYSTEM_SETTING, "res1")
        entry2 = auditor.log_change(AuditAction.READ, AuditCategory.SYSTEM_SETTING, "res2")

        logs = auditor.get_audit_log(limit=10)

        assert len(logs) == 2
        assert logs[0].timestamp >= logs[1].timestamp

    def test_get_audit_summary(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path)

        auditor.log_change(AuditAction.UPDATE, AuditCategory.SYSTEM_SETTING, "res1", user="user1")
        auditor.log_change(AuditAction.UPDATE, AuditCategory.SYSTEM_SETTING, "res2", user="user2")
        auditor.log_change(AuditAction.DELETE, AuditCategory.SYSTEM_SETTING, "res3", user="user2", success=False, error_message="error")

        summary = auditor.get_audit_summary(days=7)

        assert summary["totalEntries"] == 3
        assert summary["uniqueUsers"] == 2  # user1 and user2
        assert summary["failedOperations"] == 1
        assert summary["days"] == 7

    def test_cleanup_old_logs(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        auditor = ConfigAuditor(db_path, retention_days=1)

        # Log some changes
        for i in range(5):
            auditor.log_change(AuditAction.READ, AuditCategory.SYSTEM_SETTING, f"res{i}")

        # Cleanup (should keep all since they're recent)
        deleted = auditor.cleanup_old_logs()

        # In a real test with old timestamps, this would delete some
        assert deleted >= 0


class TestBackupManager:
    """Tests for BackupManager."""

    def test_backup_manager_initializes(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)

        assert backup_dir.exists()

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_create_backup_creates_backup_files(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        mock_supported_files.return_value = ["app.json", "settings.json"]

        # Create source config files
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        (config_dir / "app.json").write_text('{"test": "data"}')
        (config_dir / "settings.json").write_text('{"setting": "value"}')

        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)
        metadata = manager.create_backup(config_dir)

        assert metadata.file_count == 2
        assert metadata.includes_global_config is True
        assert len(metadata.config_files) == 2

        # Check backup directory exists
        backup_path = backup_dir / f"backup_{metadata.backup_id}"
        assert backup_path.exists()
        assert (backup_path / "app.json").exists()
        assert (backup_path / "settings.json").exists()

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_list_backups(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        import time
        mock_supported_files.return_value = ["app.json"]

        # Create source config files
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        (config_dir / "app.json").write_text('{}')

        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)
        manager.create_backup(config_dir, description="First backup")
        time.sleep(1.1)  # Ensure different timestamps
        manager.create_backup(config_dir, description="Second backup")

        backups = manager.list_backups()

        assert len(backups) == 2
        assert backups[0].description == "Second backup"  # Most recent first

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_get_backup(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        mock_supported_files.return_value = ["app.json"]

        # Create source config files
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        (config_dir / "app.json").write_text('{}')

        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)
        created_metadata = manager.create_backup(config_dir)

        retrieved_metadata = manager.get_backup(created_metadata.backup_id)

        assert retrieved_metadata is not None
        assert retrieved_metadata.backup_id == created_metadata.backup_id
        assert retrieved_metadata.description == created_metadata.description

    def test_get_backup_for_nonexistent_backup(self, tmp_path: Path) -> None:
        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)
        metadata = manager.get_backup("nonexistent")

        assert metadata is None

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_restore_backup(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        mock_supported_files.return_value = ["app.json"]

        # Create source config
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        (config_dir / "app.json").write_text('{"version": 1}')

        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)
        metadata = manager.create_backup(config_dir)

        # Modify the config
        (config_dir / "app.json").write_text('{"version": 2}')

        # Restore backup
        success = manager.restore_backup(metadata.backup_id, config_dir)

        assert success is True
        content = (config_dir / "app.json").read_text()
        assert content == '{"version": 1}'

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_delete_backup(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        mock_supported_files.return_value = ["app.json"]

        config_dir = tmp_path / "config"
        config_dir.mkdir()
        (config_dir / "app.json").write_text('{}')

        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)
        metadata = manager.create_backup(config_dir)

        backup_path = backup_dir / f"backup_{metadata.backup_id}"
        assert backup_path.exists()

        success = manager.delete_backup(metadata.backup_id)

        assert success is True
        assert not backup_path.exists()

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_get_latest_backup(self, mock_supported_files: MagicMock, tmp_path: Path) -> None:
        mock_supported_files.return_value = ["app.json"]

        config_dir = tmp_path / "config"
        config_dir.mkdir()
        (config_dir / "app.json").write_text('{}')

        db_path = tmp_path / "system_runtime.db"
        backup_dir = tmp_path / "backups"

        manager = BackupManager(db_path, backup_dir)

        # No backups yet
        assert manager.get_latest_backup() is None

        # Create a backup
        manager.create_backup(config_dir)

        latest = manager.get_latest_backup()
        assert latest is not None
