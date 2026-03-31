"""Utility functions for migration operations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable
from datetime import datetime, timezone

from src.main.migration.base import MigrationContext, MigrationReport


class MigrationValidator:
    """Validation utilities for migration operations."""

    @staticmethod
    def validate_database_integrity(db_path: Path) -> tuple[bool, list[str]]:
        """Validate database integrity."""
        warnings = []
        try:
            if not db_path.exists():
                return False, ["Database file does not exist"]

            # Try to open and check basic integrity
            from src.main.infra.db import SQLiteDatabase
            db = SQLiteDatabase(db_path)

            # Check schema_meta table
            try:
                meta = db.fetch_one("SELECT * FROM schema_meta LIMIT 1")
                if meta is None:
                    warnings.append("No schema metadata found")
            except Exception as e:
                warnings.append(f"Schema metadata check failed: {str(e)}")

            return len(warnings) == 0, warnings

        except Exception as e:
            return False, [f"Database validation failed: {str(e)}"]

    @staticmethod
    def validate_config_consistency(root_path: Path) -> tuple[bool, list[str]]:
        """Validate configuration consistency."""
        warnings = []
        try:
            # Check config files exist
            config_dir = root_path / "res" / "config"
            if not config_dir.exists():
                warnings.append("Config directory does not exist")
                return False, warnings

            # Check required config files
            required_files = ["app.json", "settings.json", "plugins.json"]
            for file_name in required_files:
                file_path = config_dir / file_name
                if not file_path.exists():
                    warnings.append(f"Config file missing: {file_name}")

            # Check for consistency between config files
            try:
                app_config = json.load((config_dir / "app.json").open(encoding="utf-8"))
                plugins_config = json.load((config_dir / "plugins.json").open(encoding="utf-8"))

                # Check if plugins reference exist in app config
                plugin_ids = list(plugins_config.get("plugins", {}).keys())
                if plugin_ids:
                    # Validate plugin scan path
                    scan_path = app_config.get("plugin_scan_path", "plugins")
                    scan_path = Path(scan_path)
                    if not scan_path.exists():
                        warnings.append(f"Plugin scan path does not exist: {scan_path}")

            except Exception as e:
                warnings.append(f"Config consistency check failed: {str(e)}")

            return len(warnings) == 0, warnings

        except Exception as e:
            return False, [f"Config validation failed: {str(e)}"]

    @staticmethod
    def validate_account_data(legacy_data: dict[str, Any]) -> tuple[bool, list[str]]:
        """Validate legacy account data structure."""
        warnings = []
        try:
            accounts = legacy_data.get("accounts", {})
            if not isinstance(accounts, dict):
                warnings.append("Accounts data is not a dictionary")
                return False, warnings

            for plugin_id, plugin_accounts in accounts.items():
                if not isinstance(plugin_accounts, dict):
                    warnings.append(f"Plugin {plugin_id} accounts is not a dictionary")
                    continue

                for account_id, account_data in plugin_accounts.items():
                    if not isinstance(account_data, dict):
                        warnings.append(f"Account {account_id} data is not a dictionary")
                        continue

                    # Check required fields
                    required_fields = ["account_id", "plugin_id", "display_name"]
                    for field in required_fields:
                        if field not in account_data:
                            warnings.append(f"Account {account_id} missing required field: {field}")

                    # Check config field if present
                    if "config" in account_data and not isinstance(account_data["config"], dict):
                        warnings.append(f"Account {account_id} config is not a dictionary")

            return len(warnings) == 0, warnings

        except Exception as e:
            return False, [f"Account data validation failed: {str(e)}"]

    @staticmethod
    def validate_environment_setup(context: MigrationContext) -> tuple[bool, list[str]]:
        """Validate environment setup for migration."""
        warnings = []
        passed = True

        # Check directories exist
        required_dirs = [
            context.root_path / "res",
            context.resource_root,
            context.metadata_dir
        ]

        for dir_path in required_dirs:
            if not dir_path.exists():
                warnings.append(f"Required directory does not exist: {dir_path}")
                passed = False

        # Check schema files exist
        schema_dir = context.root_path / "res" / "schema"
        schema_files = [
            "privacy_db_schema.sql",
            "system_runtime_db_schema.sql",
            "runtime_db_schema.sql"
        ]

        for schema_file in schema_files:
            file_path = schema_dir / schema_file
            if not file_path.exists():
                warnings.append(f"Schema file does not exist: {schema_file}")
                passed = False

        return passed, warnings


class MigrationReporter:
    """Reporting utilities for migration operations."""

    @staticmethod
    def generate_migration_summary(context: MigrationContext) -> dict[str, Any]:
        """Generate migration summary report."""
        summary = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "project_root": str(context.root_path),
            "resource_root": str(context.resource_root),
            "databases": {},
            "config_status": {},
            "migration_directories": {
                "migration": str(context.migration_dir),
                "metadata": str(context.metadata_dir)
            }
        }

        # Check database status
        databases = [
            ("privacy_db", context.privacy_db),
            ("system_runtime_db", context.system_runtime_db),
            ("runtime_db", context.runtime_db)
        ]

        for db_name, db in databases:
            if db:
                db_path = db.path
                status = {
                    "path": str(db_path),
                    "exists": db_path.exists(),
                    "size_mb": db_path.stat().st_size / 1024 / 1024 if db_path.exists() else 0
                }
                summary["databases"][db_name] = status
            else:
                summary["databases"][db_name] = {"error": "Not initialized"}

        # Check config status
        config_dir = context.root_path / "res" / "config"
        if config_dir.exists():
            config_files = ["app.json", "settings.json", "plugins.json"]
            for file_name in config_files:
                file_path = config_dir / file_name
                summary["config_status"][file_name] = {
                    "exists": file_path.exists(),
                    "size_mb": file_path.stat().st_size / 1024 / 1024 if file_path.exists() else 0
                }
        else:
            summary["config_status"] = {"error": "Config directory does not exist"}

        return summary

    @staticmethod
    def save_migration_report(report: MigrationReport, output_dir: Path) -> Path:
        """Save migration report to file."""
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save with timestamp
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        report_path = output_dir / f"migration_report_{timestamp}.json"

        report.save(report_path)

        # Also save as latest
        latest_path = output_dir / "migration_report_latest.json"
        try:
            latest_path.unlink()
        except FileNotFoundError:
            pass
        latest_path.symlink_to(report_path.name)

        return report_path

    @staticmethod
    def create_cutover_checklist() -> dict[str, Any]:
        """Create cutover checklist."""
        return {
            "pre_cutover_checks": [
                {
                    "id": "privacy_db_initialized",
                    "name": "Privacy database initialized",
                    "description": "Privacy database schema is applied and ready for data"
                },
                {
                    "id": "system_runtime_db_initialized",
                    "name": "System runtime database initialized",
                    "description": "System runtime database schema is applied and ready for data"
                },
                {
                    "id": "runtime_db_initialized",
                    "name": "Runtime database initialized",
                    "description": "Runtime database schema is applied and ready for data"
                },
                {
                    "id": "config_files_present",
                    "name": "Config files present",
                    "description": "/res/config/*.json files exist and are valid"
                },
                {
                    "id": "accounts_migrated",
                    "name": "Accounts migrated",
                    "description": "All accounts have been migrated from legacy JSON to privacy database"
                },
                {
                    "id": "publish_tasks_drained",
                    "name": "Publish tasks drained",
                    "description": "All in-progress and pending publish tasks have been handled"
                },
                {
                    "id": "repo_context_established",
                    "name": "Repository context established",
                    "description": "Shared repository context is properly configured"
                }
            ],
            "cutover_actions": [
                {
                    "id": "set_cutover_flag",
                    "name": "Set cutover flag",
                    "description": "Mark migration phase as CP-2 in cutover state"
                },
                {
                    "id": "disable_legacy_writes",
                    "name": "Disable legacy writes",
                    "description": "Stop writing to legacy files (accounts.json, platform_config.json)"
                },
                {
                    "id": "update_read_paths",
                    "name": "Update read paths",
                    "description": "Configure services to read from target storage first"
                }
            ],
            "post_cutover_verifications": [
                {
                    "id": "target_storage_accessible",
                    "name": "Target storage accessible",
                    "description": "Verify all target storage paths are accessible"
                },
                {
                    "id": "legacy_fallback_works",
                    "name": "Legacy fallback works",
                    "description": "Verify legacy fallback paths are still functional for emergencies"
                },
                {
                    "id": "services_functional",
                    "name": "Services functional",
                    "description": "All platform services are functioning with new storage"
                },
                {
                    "id": "no_data_loss",
                    "name": "No data loss",
                    "description": "Verify no data was lost during cutover"
                }
            ]
        }


class MigrationLogger:
    """Logging utilities for migration operations."""

    @staticmethod
    def log_migration_step(step_name: str, action: str, details: dict[str, Any]) -> None:
        """Log a migration step."""
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": step_name,
            "action": action,
            "details": details
        }

        # Log to file
        log_file_path = Path("res/migration/migration_steps.log")
        log_file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(log_file_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")

    @staticmethod
    def log_error(step_name: str, error: Exception, context: dict[str, Any] | None = None) -> None:
        """Log an error."""
        error_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": step_name,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "context": context or {}
        }

        # Log to file
        log_file_path = Path("res/migration/migration_errors.log")
        log_file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(log_file_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(error_entry) + "\n")


class MigrationSanitizer:
    """Sanitization utilities for migration operations."""

    @staticmethod
    def sanitize_account_data(account_data: dict[str, Any]) -> dict[str, Any]:
        """Sanitize account data for migration."""
        # Remove sensitive fields
        sensitive_fields = [
            "password", "token", "secret", "key", "auth", "credential",
            "cookie", "session", "access_token", "refresh_token"
        ]

        sanitized = dict(account_data)

        # Remove sensitive fields
        for field in sensitive_fields:
            if field in sanitized:
                del sanitized[field]
            elif field + "_encrypted" in sanitized:
                del sanitized[field + "_encrypted"]

        return sanitized

    @staticmethod
    def sanitize_legacy_path(path: str) -> str:
        """Sanitize legacy path for logging."""
        # Remove user-specific parts
        path_parts = path.split("/")
        for i, part in enumerate(path_parts):
            if part.startswith("~") or part in ["Users", "home", "user"]:
                path_parts[i] = "[USER]"

        return "/".join(path_parts)


__all__ = [
    "MigrationValidator",
    "MigrationReporter",
    "MigrationLogger",
    "MigrationSanitizer",
]