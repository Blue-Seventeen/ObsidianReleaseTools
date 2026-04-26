"""Compatibility bridge for legacy read/write during transition period."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json

from src.main.accounts.repository import AccountRepository
from src.main.config.loader import load_config_payload, save_config_payload
from src.main.publish.repository import PublishRepository
from src.main.infra.db import SQLiteDatabase
from src.main.migration.base import MigrationContext


@dataclass
class BridgeConfig:
    """Configuration for compatibility bridge behavior."""
    target_first_read: bool = True  # Read from target first, fallback to legacy
    dual_write_legacy: bool = False  # Legacy files are read-only import sources
    force_fallback: bool = False  # Force legacy reading for testing
    projection_enabled: bool = False  # Do not regenerate res/runtime JSON projections


class LegacyReadBridge:
    """Handle legacy read operations with fallback to target."""

    def __init__(
        self,
        context: MigrationContext,
        config: BridgeConfig,
        accounts_repo: AccountRepository | None = None
    ) -> None:
        self.context = context
        self.config = config
        self.accounts_repo = accounts_repo

    def read_global_config(self) -> dict[str, Any]:
        """Read global config with legacy fallback."""
        # Try to read from target config first
        try:
            app_config = load_config_payload("app.json", root_path=self.context.root_path)

            # During CP-1, migrate legacy runtime_path if present
            if "_legacy_runtime_path" in app_config and "runtime_path" not in app_config:
                # runtime_path has been migrated to storage structure
                # Remove legacy field during transition
                app_config.pop("_legacy_runtime_path", None)
                save_config_payload("app.json", app_config, root_path=self.context.root_path)

            return app_config
        except Exception:
            if self.config.force_fallback:
                # Fallback for testing
                self._create_legacy_config()
            return self._create_legacy_config()

    def read_plugin_config(self, plugin_id: str) -> dict[str, Any]:
        """Read plugin config with legacy fallback."""
        # Plugin configs are currently in plugins.json
        return self._read_plugin_config_fallback(plugin_id)

    def read_accounts(self, plugin_id: str) -> list[dict[str, Any]]:
        """Read accounts with target-first fallback."""
        if self.config.target_first_read and self.context.privacy_db:
            # Try to read from privacy database first
            try:
                accounts = self.context.privacy_db.fetch_all(
                    "SELECT * FROM accounts WHERE plugin_id = ?",
                    (plugin_id,)
                )
                if accounts:
                    return accounts
            except Exception:
                pass

        # Fallback to legacy accounts.json
        if self.accounts_repo:
            try:
                data = self.accounts_repo.load()
                return [
                    record
                    for plugin, plugin_accounts in data.get("accounts", {}).items()
                    for account_id, record in plugin_accounts.items()
                    if plugin == plugin_id
                ]
            except Exception:
                return []

        return []

    def read_account(self, plugin_id: str, account_id: str) -> dict[str, Any] | None:
        """Read single account with target-first fallback."""
        if self.config.target_first_read and self.context.privacy_db:
            # Try to read from privacy database first
            account = self.context.privacy_db.fetch_one(
                "SELECT * FROM accounts WHERE plugin_id = ? AND account_id = ?",
                (plugin_id, account_id)
            )
            if account:
                return account

        # Fallback to legacy accounts.json
        if self.accounts_repo:
            record = self.accounts_repo.get(plugin_id, account_id)
            return record.to_dict() if record else None

        return None

    def read_active_account(self, plugin_id: str) -> dict[str, Any] | None:
        """Read active account with target-first fallback."""
        if self.config.target_first_read and self.context.privacy_db:
            # Try to read from privacy database - find default account
            account = self.context.privacy_db.fetch_one(
                "SELECT * FROM accounts WHERE plugin_id = ? AND is_default = 1 LIMIT 1",
                (plugin_id,)
            )
            if account:
                return account

        # Fallback to legacy active_accounts
        if self.accounts_repo:
            try:
                data = self.accounts_repo.load()
                active_pointer = data.get("active_accounts", {}).get(plugin_id)
                if active_pointer:
                    return self.read_account(plugin_id, active_pointer["account_id"])
            except Exception:
                pass

        return None

    def _read_plugin_config_fallback(self, plugin_id: str) -> dict[str, Any]:
        """Read plugin config with fallback."""
        try:
            plugins_config = load_config_payload("plugins.json", root_path=self.context.root_path)
            plugin_data = plugins_config.get("plugins", {}).get(plugin_id, {})
            settings = plugin_data.get("settings", {})
            advanced = plugin_data.get("advanced", {})

            merged = dict(settings)
            if advanced:
                merged["advanced"] = advanced

            return merged
        except Exception:
            return {"enabled": True, "settings": {}}

    def _create_legacy_config(self) -> dict[str, Any]:
        """Create legacy configuration for fallback."""
        return {
            "marker_name": "Hack3rxReleaseTools",
            "vault_path": str(self.context.resource_root.parent),
            "runtime_path": str(self.context.resource_root / "state"),
            "plugin_scan_path": "plugins",
            "default_browser_path": "",
            "storage": {
                "config_root": str(self.context.resource_root / "config"),
                "privacy_db_path": str(self.context.root_path / "res" / "db" / "privacy.db"),
                "system_runtime_db_path": str(self.context.root_path / "res" / "db" / "system_runtime.db"),
                "platform_draft_vault_path": str(self.context.root_path / "res" / "vaults" / "platform_drafts"),
                "resource_runtime_dirname": ".hack3rxPublisher",
                "runtime_db_filename": "runtime.db"
            }
        }


class LegacyWriteBridge:
    """Handle legacy write operations with target-first dual-write."""

    def __init__(
        self,
        context: MigrationContext,
        config: BridgeConfig,
        accounts_repo: AccountRepository | None = None,
        publish_repo: PublishRepository | None = None
    ) -> None:
        self.context = context
        self.config = config
        self.accounts_repo = accounts_repo
        self.publish_repo = publish_repo

    def write_global_config(self, config: dict[str, Any]) -> bool:
        """Write global config to target with optional legacy projection."""
        try:
            # Always write to target config
            save_config_payload("app.json", config, root_path=self.context.root_path)

            # Legacy projection for CP-1 period
            if self.config.projection_enabled:
                legacy_config = dict(config)
                legacy_config["runtime_path"] = legacy_config.get("storage", {}).get("config_root") or legacy_config.get("runtime_path", "")
                save_config_payload("app.json", legacy_config, root_path=self.context.root_path)

            return True
        except Exception:
            return False

    def write_plugin_config(self, plugin_id: str, config: dict[str, Any]) -> bool:
        """Write plugin config to target."""
        try:
            plugins_config = load_config_payload("plugins.json", root_path=self.context.root_path)
            if "plugins" not in plugins_config:
                plugins_config["plugins"] = {}

            entry = dict(plugins_config["plugins"].get(plugin_id, {}))

            settings_patch = dict(config or {})
            advanced_patch = settings_patch.pop("advanced", None)

            entry["enabled"] = bool(entry.get("enabled", True))
            entry["settings"] = deep_merge_dicts(entry.get("settings"), settings_patch)
            if advanced_patch is not None:
                entry["advanced"] = deep_merge_dicts(entry.get("advanced"), advanced_patch if isinstance(advanced_patch, Mapping) else {"value": advanced_patch})

            plugins_config["plugins"][plugin_id] = entry
            save_config_payload("plugins.json", plugins_config, root_path=self.context.root_path)

            return True
        except Exception:
            return False

    def write_account(self, account_data: dict[str, Any]) -> bool:
        """Write account to target with optional legacy projection."""
        try:
            # Always write to target (privacy database)
            if self.context.privacy_db:
                # Update or insert account
                self.context.privacy_db.execute(
                    """
                    INSERT OR REPLACE INTO accounts
                    (account_id, plugin_id, platform_id, display_name, account_handle,
                     author_name, primary_login_method, is_default, priority_code,
                     status, template_id, account_config_json, advanced_json, tags_json,
                     quota_group_id, last_login_at, last_sync_at, last_publish_at,
                     created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        account_data["account_id"],
                        account_data["plugin_id"],
                        account_data.get("platform_id", ""),
                        account_data.get("display_name", ""),
                        account_data.get("account_handle", ""),
                        account_data.get("author_name", ""),
                        account_data.get("primary_login_method", ""),
                        account_data.get("is_default", 0),
                        account_data.get("priority_code", "normal"),
                        account_data.get("status", "offline"),
                        account_data.get("template_id", ""),
                        json.dumps(account_data.get("account_config_json", {})),
                        json.dumps(account_data.get("advanced_json", {})),
                        json.dumps(account_data.get("tags_json", [])),
                        account_data.get("quota_group_id", ""),
                        account_data.get("last_login_at", ""),
                        account_data.get("last_sync_at", ""),
                        account_data.get("last_publish_at", ""),
                        account_data.get("created_at", datetime.now(timezone.utc).isoformat()),
                        datetime.now(timezone.utc).isoformat()
                    )
                )

            # Legacy projection for CP-1 period
            if self.config.dual_write_legacy and self.accounts_repo:
                self._project_to_legacy(account_data)

            return True
        except Exception:
            return False

    def write_active_account(self, plugin_id: str, account_id: str) -> bool:
        """Write active account to target with optional legacy projection."""
        try:
            # Update is_default flag in privacy database
            if self.context.privacy_db:
                # Set this account as default
                self.context.privacy_db.execute(
                    "UPDATE accounts SET is_default = 0 WHERE plugin_id = ?",
                    (plugin_id,)
                )
                self.context.privacy_db.execute(
                    "UPDATE accounts SET is_default = 1 WHERE plugin_id = ? AND account_id = ?",
                    (plugin_id, account_id)
                )

            # Legacy projection
            if self.config.dual_write_legacy and self.accounts_repo:
                self.accounts_repo.set_active(plugin_id, account_id)

            return True
        except Exception:
            return False

    def _project_to_legacy(self, account_data: dict[str, Any]) -> None:
        """Project account data to legacy format."""
        if not self.accounts_repo:
            return

        # Create legacy account format
        legacy_account = {
            "display_name": account_data.get("display_name", ""),
            "config": json.loads(account_data.get("account_config_json", "{}")),
            "credentials": {},  # Would need to be mapped from privacy DB
            "session_summary": {},  # Would need to be mapped from privacy DB
            "advanced": json.loads(account_data.get("advanced_json", "{}")),
            "created_at": account_data.get("created_at", datetime.now(timezone.utc).isoformat()),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

        # Upsert to legacy repo
        from src.main.accounts.models import AccountRecord
        account_record = AccountRecord(
            account_id=account_data["account_id"],
            plugin_id=account_data["plugin_id"],
            display_name=legacy_account["display_name"],
            config=legacy_account["config"],
            advanced=legacy_account["advanced"],
            created_at=legacy_account["created_at"],
            updated_at=legacy_account["updated_at"]
        )
        self.accounts_repo.upsert(account_record)

    def get_legacy_file_path(self, file_type: str) -> Path | None:
        """Get path to legacy file for compatibility."""
        resource_root = self.context.resource_root
        if file_type == "accounts":
            return resource_root / "runtime" / "accounts.json"
        elif file_type == "config":
            return resource_root / "runtime" / "platform_config.json"
        return None

    def generate_legacy_projection(self, file_type: str) -> bool:
        """Generate legacy projection file."""
        if not self.config.projection_enabled:
            return False

        try:
            if file_type == "accounts" and self.accounts_repo:
                # Generate accounts.json projection
                data = self.accounts_repo.dump()
                legacy_path = self.get_legacy_file_path("accounts")
                if legacy_path:
                    legacy_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(legacy_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                    return True
            elif file_type == "config":
                # Generate platform_config.json projection
                app_config = load_config_payload("app.json", root_path=self.context.root_path)
                legacy_path = self.get_legacy_file_path("config")
                if legacy_path:
                    legacy_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(legacy_path, "w", encoding="utf-8") as f:
                        json.dump(app_config, f, ensure_ascii=False, indent=2)
                    return True

            return False
        except Exception:
            return False


# Import for deep_merge_dicts
from typing import Mapping
def deep_merge_dicts(base: dict, patch: dict | Mapping | None) -> dict:
    """Deep merge two dictionaries."""
    if patch is None:
        return base
    result = dict(base)
    for key, value in patch.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


__all__ = [
    "BridgeConfig",
    "LegacyReadBridge",
    "LegacyWriteBridge",
]
