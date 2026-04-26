"""Runtime path migration from legacy to target state."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import json

from src.main.config.loader import load_config_payload, save_config_payload
from src.main.migration.base import (
    BaseMigrator,
    MigrationResult,
    MigrationContext,
)


@dataclass
class RuntimePathMapping:
    """Mapping from legacy runtime_path to target storage paths."""
    legacy_runtime_path: str = ""
    config_root: str = ""
    privacy_db_path: str = ""
    system_runtime_db_path: str = ""
    platform_draft_vault_path: str = ""
    resource_runtime_dirname: str = ".hack3rxPublisher"
    runtime_db_filename: str = "runtime.db"


class RuntimePathMigrator(BaseMigrator):
    """Migrate runtime_path from legacy field to target storage structure."""

    def get_name(self) -> str:
        return "RuntimePathMigrator"

    def migrate(self) -> MigrationResult:
        """Execute runtime_path migration."""
        try:
            # Load current config
            app_config = load_config_payload("app.json", root_path=self.context.root_path)

            # Extract legacy runtime_path if present
            legacy_runtime_path = app_config.get("runtime_path", "")

            # If no legacy runtime_path, use default
            if not legacy_runtime_path:
                legacy_runtime_path = str(self.context.resource_root / "runtime")

            # Create mapping
            mapping = RuntimePathMapping(
                legacy_runtime_path=legacy_runtime_path,
                config_root=str(self.context.resource_root / "config"),
                privacy_db_path=str(self.context.root_path / "res" / "db" / "privacy.db"),
                system_runtime_db_path=str(self.context.root_path / "res" / "db" / "system_runtime.db"),
                platform_draft_vault_path=str(self.context.root_path / "res" / "vaults" / "platform_drafts"),
                resource_runtime_dirname=".hack3rxPublisher",
                runtime_db_filename="runtime.db"
            )

            # Update app config with target storage structure
            storage_config = {
                "config_root": mapping.config_root,
                "privacy_db_path": mapping.privacy_db_path,
                "system_runtime_db_path": mapping.system_runtime_db_path,
                "platform_draft_vault_path": mapping.platform_draft_vault_path,
                "resource_runtime_dirname": mapping.resource_runtime_dirname,
                "runtime_db_filename": mapping.runtime_db_filename
            }

            if "storage" not in app_config:
                app_config["storage"] = {}

            app_config["storage"].update(storage_config)

            # Preserve legacy runtime_path for compatibility
            if legacy_runtime_path:
                app_config["_legacy_runtime_path"] = legacy_runtime_path

            if not self.dry_run:
                # Save updated config
                save_config_payload("app.json", app_config, root_path=self.context.root_path)

            return MigrationResult(
                success=True,
                message=f"Runtime path migrated from {legacy_runtime_path} to target storage structure",
                details={
                    "legacy_runtime_path": legacy_runtime_path,
                    "target_storage": storage_config,
                    "dry_run": self.dry_run
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Runtime path migration failed: {str(e)}",
                error=str(e)
            )

    def rollback(self) -> MigrationResult:
        """Rollback runtime_path migration."""
        try:
            # Load current config
            app_config = load_config_payload("app.json", root_path=self.context.root_path)

            # Restore legacy runtime_path if present
            legacy_runtime_path = app_config.pop("_legacy_runtime_path", None)

            if legacy_runtime_path:
                app_config["runtime_path"] = legacy_runtime_path

            if not self.dry_run:
                # Save restored config
                save_config_payload("app.json", app_config, root_path=self.context.root_path)

            return MigrationResult(
                success=True,
                message="Runtime path migration rolled back",
                details={
                    "restored_runtime_path": legacy_runtime_path,
                    "dry_run": self.dry_run
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Runtime path rollback failed: {str(e)}",
                error=str(e)
            )

    def discover_legacy_files(self) -> dict[str, list[str]]:
        """Discover legacy files that used runtime_path."""
        discovered = {}

        # Load config to get legacy runtime path
        app_config = load_config_payload("app.json", root_path=self.context.root_path)
        legacy_runtime_path = app_config.get("runtime_path") or app_config.get("_legacy_runtime_path")

        if not legacy_runtime_path:
            return discovered

        runtime_dir = Path(legacy_runtime_path)

        # Discover config files
        discovered["config_files"] = []
        if (runtime_dir / "platform_config.json").exists():
            discovered["config_files"].append(str(runtime_dir / "platform_config.json"))

        # Discover account files
        discovered["account_files"] = []
        if (runtime_dir / "accounts.json").exists():
            discovered["account_files"].append(str(runtime_dir / "accounts.json"))

        # Discover cache directories
        discovered["cache_dirs"] = []
        if (runtime_dir / "cache").exists():
            discovered["cache_dirs"].append(str(runtime_dir / "cache"))

        return discovered

    def get_legacy_runtime_path(self) -> str | None:
        """Get legacy runtime path from config."""
        app_config = load_config_payload("app.json", root_path=self.context.root_path)
        return app_config.get("runtime_path") or app_config.get("_legacy_runtime_path")

    def is_legacy_path_active(self) -> bool:
        """Check if legacy runtime_path is still being used."""
        app_config = load_config_payload("app.json", root_path=self.context.root_path)
        # Legacy path is still active if it's in the main runtime_path field
        # and not just preserved as _legacy_runtime_path
        return "runtime_path" in app_config


__all__ = [
    "RuntimePathMapping",
    "RuntimePathMigrator",
]
