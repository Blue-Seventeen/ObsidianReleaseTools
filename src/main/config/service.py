from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import asdict, dataclass, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
import shutil
from typing import Any

from src.main.config.audit import AuditAction, AuditCategory, BackupManager, ConfigAuditor
from src.main.config.catalog import get_supported_config_files
from src.main.config.loader import (
    bootstrap_config_environment,
    deep_merge_dicts,
    get_config_root,
    get_resource_root,
    normalize_platform_config,
    split_global_config_payload,
)
from src.main.config.merger import merge_runtime_config
from src.main.config.metadata import (
    build_field_index,
    build_ui_schema,
    get_file_metadata,
    get_navigation_config,
    get_section_metadata,
    list_file_metadata,
    list_section_metadata,
    validate_field_value,
)
from src.main.config.repository import ConfigRepository
from src.main.config.runtime_state import (
    build_runtime_state_report,
    get_about_section_data,
    get_storage_section_data,
    get_storage_stats,
)
from src.main.config.schema import get_project_root
from src.main.infra.migration import initialize_system_runtime_db


def _coerce_mapping(payload: Any) -> dict[str, Any]:
    if payload is None:
        return {}
    if isinstance(payload, Mapping):
        return dict(payload)
    if is_dataclass(payload):
        return asdict(payload)
    if hasattr(payload, "to_dict"):
        data = payload.to_dict()
        if isinstance(data, Mapping):
            return dict(data)
    raise TypeError("payload must be a mapping or dataclass-like object")


def _normalize_plugin_id(plugin_id: str) -> str:
    normalized = str(plugin_id or "").strip()
    if not normalized:
        raise ValueError("plugin_id is required")
    return normalized


class ConfigService:
    def __init__(
        self,
        repository: ConfigRepository | None = None,
        *,
        root_path: Path | None = None,
    ) -> None:
        self.root_path = get_project_root(root_path)
        self.repository = repository or ConfigRepository(root_path=self.root_path)

        # Initialize auditor and backup manager lazily
        self._auditor: ConfigAuditor | None = None
        self._backup_manager: BackupManager | None = None

    def _get_system_runtime_db_path(self) -> Path:
        """Return and initialize the authoritative system runtime database.

        Configuration audit and backup metadata were historically stored in
        ``res/runtime/audit.db``. That legacy path is read-only for import.
        They now share the platform-level
        ``res/db/system_runtime.db`` with plugin/runtime metadata.
        """

        db_dir = get_resource_root(self.root_path) / "db"
        db_dir.mkdir(parents=True, exist_ok=True)
        system_runtime_db_path = db_dir / "system_runtime.db"
        legacy_system_runtime_db_path = get_resource_root(self.root_path) / "runtime" / "system_runtime.db"
        if legacy_system_runtime_db_path.exists() and not system_runtime_db_path.exists():
            shutil.copy2(legacy_system_runtime_db_path, system_runtime_db_path)
        initialize_system_runtime_db(system_runtime_db_path)
        self._migrate_legacy_audit_db(system_runtime_db_path)
        return system_runtime_db_path

    def _migrate_legacy_audit_db(self, system_runtime_db_path: Path) -> None:
        """Best-effort copy from the legacy audit.db into system_runtime.db."""

        legacy_audit_db_path = get_resource_root(self.root_path) / "runtime" / "audit.db"
        if not legacy_audit_db_path.exists():
            return
        if legacy_audit_db_path.resolve(strict=False) == system_runtime_db_path.resolve(strict=False):
            return

        try:
            import sqlite3

            source_uri = f"file:{legacy_audit_db_path.as_posix()}?mode=ro"
            with sqlite3.connect(source_uri, uri=True) as source, sqlite3.connect(system_runtime_db_path) as target:
                source.row_factory = sqlite3.Row
                target.row_factory = sqlite3.Row

                def table_exists(table_name: str) -> bool:
                    row = source.execute(
                        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                        (table_name,),
                    ).fetchone()
                    return row is not None

                def copy_table(table_name: str, columns: list[str]) -> None:
                    if not table_exists(table_name):
                        return
                    column_sql = ", ".join(columns)
                    placeholders = ", ".join("?" for _ in columns)
                    rows = source.execute(f"SELECT {column_sql} FROM {table_name}").fetchall()
                    if not rows:
                        return
                    target.executemany(
                        f"INSERT OR IGNORE INTO {table_name} ({column_sql}) VALUES ({placeholders})",
                        [tuple(row[column] for column in columns) for row in rows],
                    )

                copy_table(
                    "audit_log",
                    [
                        "id",
                        "timestamp",
                        "action",
                        "category",
                        "resource_id",
                        "user",
                        "changes",
                        "old_values",
                        "new_values",
                        "ip_address",
                        "user_agent",
                        "success",
                        "error_message",
                    ],
                )
                copy_table(
                    "backup_metadata",
                    [
                        "backup_id",
                        "created_at",
                        "version",
                        "description",
                        "file_count",
                        "total_size_bytes",
                        "config_files",
                        "includes_global_config",
                        "includes_plugin_configs",
                        "includes_accounts",
                    ],
                )
                target.commit()
        except Exception:
            # Legacy audit migration must never block settings startup.
            return

    @property
    def auditor(self) -> ConfigAuditor:
        """Get or create the configuration auditor."""
        if self._auditor is None:
            self._auditor = ConfigAuditor(self._get_system_runtime_db_path())
        return self._auditor

    @property
    def backup_manager(self) -> BackupManager:
        """Get or create the backup manager."""
        if self._backup_manager is None:
            state_dir = get_resource_root(self.root_path) / "state"
            backup_dir = state_dir / "backups"
            self._backup_manager = BackupManager(
                db_path=str(self._get_system_runtime_db_path()),
                backup_dir=backup_dir,
                auditor=self.auditor,
            )
        return self._backup_manager

    def get_global_config(self) -> dict[str, Any]:
        return self.repository.read_global_config()

    def update_global_config(self, payload: Mapping[str, Any] | Any) -> dict[str, Any]:
        coerced_payload = _coerce_mapping(payload)

        # Map camelCase frontend field names to snake_case config keys
        if "defaultBrowserPath" in coerced_payload:
            coerced_payload["driver_path"] = coerced_payload.pop("defaultBrowserPath")
        if "autoStart" in coerced_payload:
            coerced_payload["launch_on_startup"] = coerced_payload.pop("autoStart")

        # Use split_global_config_payload to properly handle the payload
        split_payload = split_global_config_payload(coerced_payload, root_path=self.root_path)

        # Write the updated configuration
        for file_name, file_payload in split_payload.items():
            from src.main.config.loader import save_config_payload
            save_config_payload(file_name, file_payload, root_path=self.root_path)

        # Return the updated configuration
        return self.get_global_config()

    def get_plugin_config(self, plugin_id: str) -> dict[str, Any]:
        return self.repository.read_plugin_config(_normalize_plugin_id(plugin_id))

    def update_plugin_config(self, plugin_id: str, payload: Mapping[str, Any] | Any) -> dict[str, Any]:
        normalized_plugin_id = _normalize_plugin_id(plugin_id)
        current = self.repository.read_plugin_config(normalized_plugin_id)
        merged = deep_merge_dicts(current, _coerce_mapping(payload))
        self.repository.write_plugin_config(normalized_plugin_id, merged)
        return self.get_plugin_config(normalized_plugin_id)

    def get_resource_repository_config(self) -> dict[str, Any]:
        """Get resource repository configuration."""
        from src.main.config.loader import load_config_payload
        config = load_config_payload("resource_repository.json", root_path=self.root_path)
        return self._migrate_resource_repository_config(config)

    def _migrate_resource_repository_config(self, config: dict[str, Any]) -> dict[str, Any]:
        """Migrate old flat format to new nested format."""
        # Migrate top-level fields to nested structure
        if "default_open_directory" in config and "repository" not in config:
            config["repository"] = {}
        if "default_open_directory" in config and "default_open_directory" not in config.get("repository", {}):
            config.setdefault("repository", {})["default_open_directory"] = config.pop("default_open_directory")
        if "asset_directory" in config and "asset_directory" not in config.get("repository", {}):
            config.setdefault("repository", {})["asset_directory"] = config.pop("asset_directory")
        if "auto_sync_enabled" in config and "auto_sync_enabled" not in config.get("repository", {}):
            config.setdefault("repository", {})["auto_sync_enabled"] = config.pop("auto_sync_enabled")
        if "passive_sync_interval_seconds" in config and "passive_sync_interval_seconds" not in config.get("repository", {}):
            config.setdefault("repository", {})["passive_sync_interval_seconds"] = config.pop("passive_sync_interval_seconds")

        # Migrate fixed_virtual_folders to virtual_folders.items
        if "fixed_virtual_folders" in config:
            if "virtual_folders" not in config:
                config["virtual_folders"] = {}
            if "items" not in config["virtual_folders"]:
                config["virtual_folders"]["items"] = []
            # Map old format to new format
            for item in config.pop("fixed_virtual_folders", []):
                new_item = {
                    "key": item.get("key"),
                    "name": item.get("label", item.get("key")),
                    "query_rule": item.get("query_rule"),
                    "count": 0,
                }
                # Check if already exists
                if not any(i.get("key") == new_item["key"] for i in config["virtual_folders"]["items"]):
                    config["virtual_folders"]["items"].append(new_item)

        # Migrate folder_category_options to folder_categories.options
        if "folder_category_options" in config:
            if "folder_categories" not in config:
                config["folder_categories"] = {}
            if "options" not in config["folder_categories"]:
                config["folder_categories"]["options"] = []
            for item in config.pop("folder_category_options", []):
                if not any(o.get("code") == item.get("code") for o in config["folder_categories"]["options"]):
                    config["folder_categories"]["options"].append(item)

        return config

    def update_resource_repository_config(self, payload: Mapping[str, Any] | Any) -> dict[str, Any]:
        """Update resource repository configuration."""
        from src.main.config.loader import load_config_payload, save_config_payload

        current = self.get_resource_repository_config()
        # Migrate old format before merging
        current = self._migrate_resource_repository_config(current)
        merged = deep_merge_dicts(current, _coerce_mapping(payload))
        save_config_payload("resource_repository.json", merged, root_path=self.root_path)
        return self.get_resource_repository_config()

    def get_merged_runtime_config(
        self,
        plugin_id: str,
        *,
        account_context: Mapping[str, Any] | Any | None = None,
        account_id: str = "",
        display_name: str = "",
        is_default: bool | None = None,
        account_config: Mapping[str, Any] | None = None,
        credentials: Mapping[str, Any] | None = None,
        overrides: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        normalized_plugin_id = _normalize_plugin_id(plugin_id)
        context = _coerce_mapping(account_context)

        resolved_account_id = str(account_id or context.get("account_id") or "").strip()
        resolved_display_name = str(display_name or context.get("display_name") or "").strip()
        resolved_is_default = is_default
        if resolved_is_default is None and "is_default" in context:
            resolved_is_default = bool(context.get("is_default"))

        resolved_account_config = deep_merge_dicts(
            context.get("config") if isinstance(context.get("config"), Mapping) else None,
            account_config,
        )
        resolved_credentials = deep_merge_dicts(
            context.get("credentials") if isinstance(context.get("credentials"), Mapping) else None,
            credentials,
        )

        return merge_runtime_config(
            plugin_id=normalized_plugin_id,
            global_config=self.get_global_config(),
            plugin_config=self.get_plugin_config(normalized_plugin_id),
            account_config=resolved_account_config,
            credentials=resolved_credentials,
            overrides=overrides,
            account_id=resolved_account_id,
            display_name=resolved_display_name,
            is_default=resolved_is_default,
        )

    # ============ System Settings Page Methods ============

    def get_system_settings_page_data(self) -> dict[str, Any]:
        """Get complete page data for system settings.

        This includes:
        - Current configuration values
        - UI schema (sections, navigation, field metadata)
        - Runtime state information
        - About section data
        - Storage statistics
        """
        from src.main.config.loader import load_config_payload

        config_root = get_config_root(self.root_path)
        resource_root = get_resource_root(self.root_path)

        # Load current configuration
        global_config = self.get_global_config()

        # Get paths for runtime state
        runtime_path = str(resource_root / "runtime")
        privacy_db_path = global_config.get("storage", {}).get(
            "secrets_path",
            str(resource_root / "db" / "privacy.db"),
        )
        system_runtime_db_path = str(resource_root / "db" / "system_runtime.db")
        cache_path = str(resource_root / "cache")

        # Build complete page data
        return {
            "config": global_config,
            "schema": build_ui_schema(root_path=self.root_path),
            "fieldIndex": build_field_index(),
            "runtimeState": build_runtime_state_report(
                runtime_path=runtime_path,
                privacy_db_path=privacy_db_path,
                system_runtime_db_path=system_runtime_db_path,
                cache_path=cache_path,
            ),
            "about": get_about_section_data(
                runtime_path=runtime_path,
                privacy_db_path=privacy_db_path,
                system_runtime_db_path=system_runtime_db_path,
            ),
            "storage": get_storage_section_data(
                runtime_path=runtime_path,
                secrets_path=privacy_db_path,
                cache_path=cache_path,
            ),
            "metadata": {
                "files": [
                    {
                        "fileName": meta.file_name,
                        "description": meta.description,
                        "schemaVersion": meta.schema_version,
                        "mutable": meta.mutable,
                    }
                    for meta in list_file_metadata()
                ],
                "sections": [
                    {
                        "id": s.id,
                        "title": s.title,
                        "icon": s.icon,
                        "iconTone": s.icon_tone,
                        "description": s.description,
                        "order": s.order,
                    }
                    for s in list_section_metadata()
                ],
            },
        }

    def update_system_settings(
        self,
        payload: Mapping[str, Any],
        *,
        user: str = "system",
        audit: bool = True,
    ) -> dict[str, Any]:
        """Update system settings with audit logging.

        Args:
            payload: Configuration updates
            user: User making the changes
            audit: Whether to log the change in audit log

        Returns:
            Updated configuration
        """
        old_config = self.get_global_config()
        new_config = self.update_global_config(payload)

        if audit:
            self.auditor.log_change(
                action=AuditAction.UPDATE,
                category=AuditCategory.SYSTEM_SETTING,
                resource_id="global_config",
                old_values=old_config,
                new_values=new_config,
                user=user,
            )

        return new_config

    def reset_system_settings(
        self,
        *,
        user: str = "system",
        audit: bool = True,
    ) -> dict[str, Any]:
        """Reset system settings to defaults.

        Args:
            user: User making the changes
            audit: Whether to log the change in audit log

        Returns:
            Reset configuration
        """
        old_config = self.get_global_config()

        # Reset to defaults by clearing and re-bootstrapping
        config_root = get_config_root(self.root_path)
        for file_name in get_supported_config_files():
            config_file = config_root / file_name
            if config_file.exists():
                config_file.unlink()

        # Force re-bootstrap
        bootstrap_config_environment(self.root_path)
        new_config = self.get_global_config()

        if audit:
            self.auditor.log_change(
                action=AuditAction.RESET,
                category=AuditCategory.SYSTEM_SETTING,
                resource_id="global_config",
                old_values=old_config,
                new_values=new_config,
                user=user,
            )

        return new_config

    def export_config(
        self,
        *,
        include_global: bool = True,
        include_plugins: bool = True,
        version: str = "v0.1.0-Beta",
    ) -> dict[str, Any]:
        """Export configuration to a portable format.

        Args:
            include_global: Include global configuration
            include_plugins: Include plugin configurations
            version: Version string for the export

        Returns:
            Exported configuration payload
        """
        export: dict[str, Any] = {
            "version": version,
            "exportTime": datetime.now(timezone.utc).isoformat(),
            "format": "obsidian_release_tools_config",
        }

        if include_global:
            export["globalConfig"] = self.get_global_config()

        if include_plugins:
            export["pluginConfigs"] = self.repository.list_plugin_configs()

        return export

    def import_config(
        self,
        payload: Mapping[str, Any],
        *,
        merge: bool = True,
        user: str = "system",
        audit: bool = True,
    ) -> dict[str, Any]:
        """Import configuration from an export payload.

        Args:
            payload: Exported configuration payload
            merge: If True, merge with existing config; if False, replace
            user: User making the changes
            audit: Whether to log the change in audit log

        Returns:
            Updated configuration
        """
        old_config = self.get_global_config()

        if "globalConfig" in payload:
            if merge:
                self.update_global_config(payload["globalConfig"])
            else:
                self.repository.write_global_config(payload["globalConfig"])

        if "pluginConfigs" in payload:
            for plugin_id, config in payload["pluginConfigs"].items():
                if merge:
                    self.update_plugin_config(plugin_id, config)
                else:
                    self.repository.write_plugin_config(plugin_id, config)

        new_config = self.get_global_config()

        if audit:
            self.auditor.log_change(
                action=AuditAction.IMPORT,
                category=AuditCategory.SYSTEM_SETTING,
                resource_id="global_config",
                old_values=old_config,
                new_values=new_config,
                user=user,
            )

        return new_config

    def create_backup(
        self,
        description: str = "",
        *,
        include_global: bool = True,
        include_plugins: bool = True,
        user: str = "system",
    ) -> dict[str, Any]:
        """Create a configuration backup.

        Args:
            description: Optional description for the backup
            include_global: Include global configuration
            include_plugins: Include plugin configurations
            user: User creating the backup

        Returns:
            Backup metadata
        """
        config_root = get_config_root(self.root_path)
        metadata = self.backup_manager.create_backup(
            config_dir=config_root,
            description=description,
            include_global=include_global,
            include_plugins=include_plugins,
        )

        return metadata.to_dict()

    def list_backups(self, limit: int = 50) -> list[dict[str, Any]]:
        """List available backups.

        Args:
            limit: Maximum number of backups to return

        Returns:
            List of backup metadata
        """
        backups = self.backup_manager.list_backups(limit=limit)
        return [b.to_dict() for b in backups]

    def get_latest_backup_info(self) -> dict[str, Any] | None:
        """Get information about the most recent backup.

        Returns:
            Backup metadata or None if no backups exist
        """
        backup = self.backup_manager.get_latest_backup()
        return backup.to_dict() if backup else None

    def restore_backup(
        self,
        backup_id: str,
        *,
        user: str = "system",
    ) -> bool:
        """Restore a configuration backup.

        Args:
            backup_id: The backup identifier
            user: User restoring the backup

        Returns:
            True if successful, False otherwise
        """
        config_root = get_config_root(self.root_path)
        return self.backup_manager.restore_backup(
            backup_id=backup_id,
            config_dir=config_root,
        )

    def get_audit_log(
        self,
        *,
        category: str | None = None,
        action: str | None = None,
        resource_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Query the audit log.

        Args:
            category: Filter by category
            action: Filter by action
            resource_id: Filter by resource ID
            limit: Maximum number of entries to return
            offset: Offset for pagination

        Returns:
            List of audit entries
        """
        category_enum = AuditCategory(category) if category else None
        action_enum = AuditAction(action) if action else None

        entries = self.auditor.get_audit_log(
            category=category_enum,
            action=action_enum,
            resource_id=resource_id,
            limit=limit,
            offset=offset,
        )

        return [e.to_dict() for e in entries]

    def get_audit_summary(self, days: int = 7) -> dict[str, Any]:
        """Get audit summary statistics.

        Args:
            days: Number of days to include in the summary

        Returns:
            Summary statistics
        """
        return self.auditor.get_audit_summary(days=days)

    def get_section_data(self, section_id: str) -> dict[str, Any]:
        """Get data for a specific settings section.

        Args:
            section_id: The section identifier

        Returns:
            Section data including current values and metadata
        """
        global_config = self.get_global_config()
        section_meta = get_section_metadata(section_id)

        if section_meta is None:
            return {"error": f"Section '{section_id}' not found"}

        from src.main.config.metadata import list_field_metadata

        fields = list_field_metadata(section_id)

        # Build section data with current values
        section_data: dict[str, Any] = {
            "id": section_meta.id,
            "title": section_meta.title,
            "icon": section_meta.icon,
            "iconTone": section_meta.icon_tone,
            "description": section_meta.description,
            "fields": [],
        }

        for field_meta in fields:
            # Navigate to the field value in global_config
            path_parts = field_meta.path.split(".")
            value = global_config
            for part in path_parts:
                value = value.get(part) if isinstance(value, dict) else None
                if value is None:
                    break

            section_data["fields"].append({
                "path": field_meta.path,
                "type": field_meta.type,
                "value": value if value is not None else field_meta.default,
                "default": field_meta.default,
                "description": field_meta.description,
                "readonly": field_meta.readonly,
                "initOnly": field_meta.init_only,
                "sensitive": field_meta.sensitive,
                "minValue": field_meta.min_value,
                "maxValue": field_meta.max_value,
                "allowedValues": field_meta.allowed_values,
            })

        return section_data

    def validate_settings_update(
        self,
        payload: Mapping[str, Any],
    ) -> tuple[bool, list[str]]:
        """Validate a settings update before applying.

        Args:
            payload: Configuration updates to validate

        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []

        for field_path, value in payload.items():
            is_valid, error_msg = validate_field_value(field_path, value)
            if not is_valid:
                errors.append(error_msg or f"Invalid value for field '{field_path}'")

        return len(errors) == 0, errors

    def get_readonly_fields(self) -> set[str]:
        """Get set of readonly field paths."""
        from src.main.config.metadata import get_readonly_fields
        return get_readonly_fields()

    def get_sensitive_fields(self) -> set[str]:
        """Get set of sensitive field paths."""
        from src.main.config.metadata import get_sensitive_fields
        return get_sensitive_fields()
