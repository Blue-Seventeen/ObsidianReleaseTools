"""Unit tests for extended ConfigService system settings methods."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.main.config.service import ConfigService


class TestSystemSettingsPageData:
    """Tests for get_system_settings_page_data."""

    def test_get_system_settings_page_data_includes_config(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)
        data = service.get_system_settings_page_data()

        assert "config" in data
        assert "schema" in data
        assert "runtimeState" in data
        assert "about" in data
        assert "storage" in data
        assert "metadata" in data

    def test_page_data_includes_navigation(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)
        data = service.get_system_settings_page_data()

        assert "navigation" in data["schema"]
        assert len(data["schema"]["navigation"]) > 0

    def test_page_data_includes_sections(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)
        data = service.get_system_settings_page_data()

        assert "sections" in data["schema"]
        assert len(data["schema"]["sections"]) > 0

    def test_page_data_includes_field_index(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)
        data = service.get_system_settings_page_data()

        assert "fieldIndex" in data
        assert "general.language" in data["fieldIndex"]

    def test_page_data_includes_about_section(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)
        data = service.get_system_settings_page_data()

        assert "aboutHero" in data["about"]
        assert data["about"]["aboutHero"]["productName"] == "Obsidian Release Tools"

    def test_page_data_includes_storage_stats(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)
        data = service.get_system_settings_page_data()

        assert "runtimeStoragePath" in data["storage"]
        assert "secretStoragePath" in data["storage"]


class TestUpdateSystemSettings:
    """Tests for update_system_settings."""

    def test_update_system_settings_updates_config(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        initial = service.get_global_config()
        new_config = service.update_system_settings({"appearance": {"theme_mode": "light"}})

        assert new_config["appearance"]["theme_mode"] == "light"

    def test_update_system_settings_logs_to_audit(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        service.update_system_settings(
            {"appearance": {"theme_mode": "light"}},
            audit=True,
        )

        logs = service.get_audit_log(limit=10)
        assert len(logs) > 0
        assert any(log["action"] == "update" for log in logs)


class TestResetSystemSettings:
    """Tests for reset_system_settings."""

    def test_reset_system_settings_restores_defaults(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        # Modify a setting
        service.update_global_config({"appearance": {"theme_mode": "light"}})

        # Reset
        reset_config = service.reset_system_settings()

        # Should be back to default
        assert reset_config["appearance"]["theme_mode"] == "dark"

    def test_reset_system_settings_logs_to_audit(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        service.reset_system_settings(audit=True)

        logs = service.auditor.get_audit_log(action="reset")
        assert len(logs) > 0


class TestExportImportConfig:
    """Tests for export_config and import_config."""

    def test_export_config_includes_global_config(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        export = service.export_config()

        assert "version" in export
        assert "exportTime" in export
        assert "globalConfig" in export

    def test_export_config_can_exlude_global(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        export = service.export_config(include_global=False)

        assert "globalConfig" not in export
        assert "pluginConfigs" in export

    def test_import_config_merges_by_default(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        export_payload = {
            "globalConfig": {
                "appearance": {"theme_mode": "light"},
            }
        }

        service.import_config(export_payload)

        config = service.get_global_config()
        assert config["appearance"]["theme_mode"] == "light"

    def test_import_config_logs_to_audit(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        export_payload = {
            "globalConfig": {
                "appearance": {"theme_mode": "light"},
            }
        }

        service.import_config(export_payload, audit=True)

        logs = service.auditor.get_audit_log(action="import")
        assert len(logs) > 0


class TestBackupRestore:
    """Tests for backup and restore operations."""

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_create_backup_succeeds(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        mock_supported_files.return_value = ["app.json", "settings.json"]

        service = ConfigService(root_path=tmp_path)
        # Ensure config files exist
        service.get_global_config()  # This triggers bootstrap

        backup = service.create_backup(description="Test backup")

        assert "backupId" in backup
        assert backup["fileCount"] > 0

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_list_backups(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        import time
        mock_supported_files.return_value = ["app.json"]

        service = ConfigService(root_path=tmp_path)
        service.get_global_config()  # Ensure config files exist

        service.create_backup(description="Backup 1")
        time.sleep(1.1)  # Ensure different timestamps
        service.create_backup(description="Backup 2")

        backups = service.list_backups()

        assert len(backups) == 2

    @patch("src.main.config.catalog.get_supported_config_files")
    def test_get_latest_backup_info(
        self,
        mock_supported_files: MagicMock,
        tmp_path: Path,
    ) -> None:
        mock_supported_files.return_value = ["app.json"]

        service = ConfigService(root_path=tmp_path)
        service.get_global_config()  # Ensure config files exist

        service.create_backup(description="Latest backup")

        latest = service.get_latest_backup_info()

        assert latest is not None
        assert latest["description"] == "Latest backup"

    def test_get_latest_backup_info_when_no_backups(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        latest = service.get_latest_backup_info()

        assert latest is None


class TestAuditLog:
    """Tests for audit log methods."""

    def test_get_audit_log_returns_entries(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        # Create some audit entries
        service.update_system_settings({"test": "value"})

        logs = service.get_audit_log(limit=10)

        assert len(logs) >= 1

    def test_get_audit_log_filters_by_category(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        service.update_system_settings({"test": "value"})

        logs = service.get_audit_log(category="system_setting")

        assert all(log["category"] == "system_setting" for log in logs)

    def test_get_audit_summary(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        service.update_system_settings({"test": "value"})

        summary = service.get_audit_summary(days=7)

        assert "totalEntries" in summary
        assert summary["totalEntries"] >= 1


class TestGetSectionData:
    """Tests for get_section_data."""

    def test_get_section_data_for_general(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        section = service.get_section_data("general")

        assert section["id"] == "general"
        assert section["title"] == "通用设置"
        assert "fields" in section
        assert len(section["fields"]) > 0

    def test_get_section_data_includes_current_values(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        section = service.get_section_data("appearance")

        # Find theme_mode field
        theme_field = next((f for f in section["fields"] if f["path"] == "appearance.theme_mode"), None)
        assert theme_field is not None
        assert "value" in theme_field
        assert theme_field["value"] == "dark"  # Default value

    def test_get_section_data_for_unknown_section(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        section = service.get_section_data("unknown")

        assert "error" in section


class TestValidateSettingsUpdate:
    """Tests for validate_settings_update."""

    def test_validate_accepts_valid_update(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        is_valid, errors = service.validate_settings_update({
            "appearance.theme_mode": "light",
        })

        assert is_valid is True
        assert len(errors) == 0

    def test_validate_rejects_invalid_value(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        is_valid, errors = service.validate_settings_update({
            "appearance.interface_scale_percent": 200,  # Exceeds max
        })

        assert is_valid is False
        assert len(errors) > 0

    def test_validate_rejects_invalid_type(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        is_valid, errors = service.validate_settings_update({
            "general.language": 123,  # Should be string
        })

        assert is_valid is False
        assert len(errors) > 0


class TestFieldAccessors:
    """Tests for field accessor methods."""

    def test_get_readonly_fields(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        readonly_fields = service.get_readonly_fields()

        assert isinstance(readonly_fields, set)
        assert len(readonly_fields) > 0

    def test_get_sensitive_fields(self, tmp_path: Path) -> None:
        service = ConfigService(root_path=tmp_path)

        sensitive_fields = service.get_sensitive_fields()

        assert isinstance(sensitive_fields, set)
