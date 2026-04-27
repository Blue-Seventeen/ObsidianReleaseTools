"""High-level facade used by the platform side to manage plugins."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from src.main.infra.db import SQLiteDatabase
from src.main.plugin_manager.installer import PluginInstaller
from src.main.plugin_manager.loader import PluginLoader
from src.main.plugin_manager.registry import PluginRegistry
from src.main.plugin_manager.whitelist import PluginWhitelistRepository


class PluginManagerService:
    """Facade exposing plugin manager operations to other platform modules."""

    def __init__(
        self,
        plugins_root: str | Path = "plugins",
        cache_root: str | Path = "res/cache/plugin_manager",
        *,
        loader: PluginLoader | None = None,
        registry: PluginRegistry | None = None,
        installer: PluginInstaller | None = None,
        whitelist_db_path: str | Path | None = None,
        auto_refresh: bool = False,
    ) -> None:
        self.plugins_root = Path(plugins_root)
        self.cache_root = Path(cache_root)
        self.loader = loader or PluginLoader(self.plugins_root, self.cache_root)
        self.registry = registry or PluginRegistry()
        self.installer = installer or PluginInstaller(self.plugins_root)
        self.whitelist_db_path = Path(whitelist_db_path) if whitelist_db_path is not None else None
        self._last_refresh_time: datetime | None = None
        self._last_refresh_error: Exception | None = None

        if auto_refresh:
            self.refresh()

    def refresh(self) -> dict[str, Any]:
        """Rescan the plugins root and rebuild the in-memory registry."""

        self._last_refresh_time = datetime.now()
        self._last_refresh_error = None

        try:
            bundles, failures = self.loader.load_all()
            self.registry.replace_all(bundles, failures)
            self._apply_persisted_plugin_statuses()
            self._sync_installed_plugin_snapshots()
        except Exception as exc:
            self._last_refresh_error = exc
            raise

        return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        """Return a serializable view of the current registry state."""

        return {
            "plugins": self.list_plugins(),
            "failures": self.list_failures(),
            "capability_index": self.registry.get_capability_index(),
            "runtime_state": self._build_runtime_state(),
        }

    def _build_runtime_state(self) -> dict[str, Any]:
        """Build runtime state snapshot for diagnostics."""

        return {
            "plugins_root": str(self.plugins_root),
            "cache_root": str(self.cache_root),
            "plugins_root_exists": self.plugins_root.exists(),
            "cache_root_exists": self.cache_root.exists(),
            "last_refresh_time": self._last_refresh_time.isoformat() if self._last_refresh_time else None,
            "last_refresh_error": {
                "type": type(self._last_refresh_error).__name__,
                "message": str(self._last_refresh_error),
            } if self._last_refresh_error else None,
            "total_plugins": len(self.registry.list_registrations()),
            "total_failures": len(self.registry.list_failures()),
            "enabled_plugins": len([r for r in self.registry.list_registrations() if r.record.status == "loaded"]),
            "disabled_plugins": len([r for r in self.registry.list_registrations() if r.record.status == "disabled"]),
            "total_capabilities": len(self.registry.get_capability_index()),
        }

    def list_plugins(self) -> list[dict[str, Any]]:
        return [registration.to_summary() for registration in self.registry.list_registrations()]

    def list_plugin_records(self):
        return self.registry.list_plugin_records()

    def list_failures(self) -> list[dict[str, Any]]:
        return [failure.to_dict() for failure in self.registry.list_failures()]

    def get_plugin(self, plugin_id: str, *, include_disabled: bool = False):
        return self.registry.get_plugin(plugin_id, include_disabled=include_disabled)

    def get_plugin_record(self, plugin_id: str):
        return self.registry.get_plugin_record(plugin_id)

    def get_plugin_details(self, plugin_id: str) -> dict[str, Any]:
        return self.registry.get_registration(plugin_id).to_detail()

    def get_capabilities(self, plugin_id: str) -> dict[str, Any]:
        return self.registry.get_capabilities(plugin_id)

    def get_config_schema(self, plugin_id: str) -> dict[str, Any]:
        return self.registry.get_config_schema(plugin_id)

    def get_account_schema(self, plugin_id: str) -> dict[str, Any]:
        return self.registry.get_account_schema(plugin_id)

    def get_style_templates(self, plugin_id: str) -> dict[str, Any]:
        return self.registry.get_style_templates(plugin_id)

    def get_publish_schema(self, plugin_id: str) -> dict[str, Any]:
        return self.registry.get_publish_schema(plugin_id)

    def find_plugins_by_capability(self, capability_name: str) -> list[dict[str, Any]]:
        return [
            registration.to_summary()
            for registration in self.registry.find_by_capability(capability_name)
        ]

    def disable_plugin(self, plugin_id: str) -> dict[str, Any]:
        summary = self.registry.disable(plugin_id).to_summary()
        self._upsert_installed_plugin_snapshot(summary)
        self._log_plugin_operation(plugin_id, "disable", "success", {"status": "disabled"})
        return summary

    def enable_plugin(self, plugin_id: str) -> dict[str, Any]:
        summary = self.registry.enable(plugin_id).to_summary()
        self._upsert_installed_plugin_snapshot(summary)
        self._log_plugin_operation(plugin_id, "enable", "success", {"status": "loaded"})
        return summary

    def install_plugin(self, source_path: str | Path, *, replace: bool = False) -> Path:
        installed_path = self.installer.install(source_path, replace=replace)
        self.refresh()
        return installed_path

    def is_plugin_package_hash_allowed(self, md5_hash: str) -> bool:
        """Check whether an uploaded plugin package hash is allowed."""

        if self.whitelist_db_path is None:
            return True
        return PluginWhitelistRepository(self.whitelist_db_path).is_hash_allowed(md5_hash)

    def uninstall_plugin(self, plugin_id: str) -> Path:
        registration = self.registry.get_registration(plugin_id)
        removed_path = self.installer.uninstall(registration.source.source_path)
        self.refresh()
        self._mark_plugin_uninstalled(plugin_id, removed_path)
        self._log_plugin_operation(plugin_id, "uninstall", "success", {"removed_path": str(removed_path)})
        return removed_path

    def get_marketplace(self) -> dict[str, Any]:
        """Return local marketplace data derived from installed plugin metadata."""

        self._sync_installed_plugin_snapshots()
        installed_plugins = self.list_plugins()
        cards = [self._build_marketplace_card(plugin) for plugin in installed_plugins]
        failures = self.list_failures()
        return {
            "source": "local",
            "sources": [
                {
                    "source_id": "local",
                    "name": "Local Plugin Marketplace",
                    "type": "installed_plugins",
                    "enabled": True,
                }
            ],
            "cards": cards,
            "installed_plugin_ids": [plugin.get("plugin_id") for plugin in installed_plugins],
            "failures": failures,
            "summary": {
                "total": len(cards),
                "installed": len(installed_plugins),
                "updates": 0,
                "failures": len(failures),
            },
        }

    def check_updates(self, plugin_id: str | None = None) -> dict[str, Any]:
        """Record a local update check.

        The MVP marketplace is local-only. Without a remote index every installed
        plugin is considered up to date, but the check is still persisted so the
        UI has real system_runtime.db state to read later.
        """

        self._sync_installed_plugin_snapshots()
        plugins = self.list_plugins()
        if plugin_id:
            plugins = [plugin for plugin in plugins if plugin.get("plugin_id") == plugin_id]
        checks = [self._record_update_check(plugin) for plugin in plugins]
        return {
            "checked_at": datetime.utcnow().isoformat(),
            "checks": checks,
            "has_updates": any(item.get("has_update") for item in checks),
        }

    def update_plugin_from_marketplace(self, plugin_id: str) -> dict[str, Any]:
        """No-op update hook for the local marketplace MVP."""

        check = self.check_updates(plugin_id=plugin_id)
        self._log_plugin_operation(plugin_id, "update_check", "success", check)
        return {
            "plugin_id": plugin_id,
            "status": "up_to_date",
            "message": "Local marketplace has no remote package to update.",
            "update_check": check,
        }

    def install_from_marketplace(self, plugin_id: str) -> dict[str, Any]:
        """Install from local marketplace.

        In the single-machine MVP, local marketplace cards are generated from
        installed plugins. Therefore this endpoint either returns the installed
        plugin or a not_found status until a remote index exists.
        """

        try:
            details = self.get_plugin_details(plugin_id)
        except Exception:
            return {
                "plugin_id": plugin_id,
                "status": "not_found",
                "message": "Plugin is not available in the local marketplace.",
            }
        self._log_plugin_operation(plugin_id, "install_from_marketplace", "success", {"status": "already_installed"})
        return {
            "plugin_id": plugin_id,
            "status": "already_installed",
            "plugin": details,
            "message": "Plugin is already installed in the local marketplace.",
        }

    def list_whitelist_entries(self) -> list[dict[str, Any]]:
        if self.whitelist_db_path is None:
            return []
        return [entry.to_dict() for entry in PluginWhitelistRepository(self.whitelist_db_path).list_whitelist()]

    def add_whitelist_entry(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.whitelist_db_path is None:
            raise RuntimeError("Plugin whitelist database is not configured.")
        entry = PluginWhitelistRepository(self.whitelist_db_path).add_to_whitelist(
            str(payload.get("md5_hash") or payload.get("md5Hash") or ""),
            plugin_id=payload.get("plugin_id") or payload.get("pluginId"),
            plugin_name=payload.get("plugin_name") or payload.get("pluginName"),
            version=payload.get("version"),
            source=payload.get("source", "manual"),
            note=payload.get("note"),
        )
        return entry.to_dict()

    def remove_whitelist_entry(self, md5_hash: str) -> bool:
        if self.whitelist_db_path is None:
            raise RuntimeError("Plugin whitelist database is not configured.")
        return PluginWhitelistRepository(self.whitelist_db_path).remove_from_whitelist(md5_hash)

    def get_all_capabilities(self) -> dict[str, Any]:
        """Return a complete capability index across all plugins."""
        return self.registry.get_capability_index()

    def get_runtime_exception_summary(self) -> dict[str, Any]:
        """Return a summary of any runtime exceptions during last refresh."""
        return {
            "last_refresh_error": {
                "type": type(self._last_refresh_error).__name__,
                "message": str(self._last_refresh_error),
            } if self._last_refresh_error else None,
            "last_refresh_time": self._last_refresh_time.isoformat() if self._last_refresh_time else None,
            "failure_count": len(self.registry.list_failures()),
            "failures_by_error_code": self._group_failures_by_error_code(),
        }

    def get_plugin_health_status(self, plugin_id: str) -> dict[str, Any]:
        """Return detailed health status for a specific plugin."""
        registration = self.registry.get_registration(plugin_id)
        return {
            "plugin_id": plugin_id,
            "status": registration.record.status,
            "source_type": registration.source.source_type,
            "source_path": str(registration.source.source_path),
            "manifest_valid": True,
            "entry_methods_present": len(registration.capabilities) > 0,
            "capability_count": len(registration.capabilities),
            "last_validation_error": None,
        }

    def list_all_plugin_health(self) -> list[dict[str, Any]]:
        """Return health status for all registered plugins."""
        return [
            self.get_plugin_health_status(registration.manifest.plugin_id)
            for registration in self.registry.list_registrations()
        ]

    def _group_failures_by_error_code(self) -> dict[str, int]:
        """Group loading failures by error code for diagnostics."""
        groups: dict[str, int] = {}
        for failure in self.registry.list_failures():
            code = failure.error_code
            groups[code] = groups.get(code, 0) + 1
        return groups

    def _system_db(self) -> SQLiteDatabase | None:
        if self.whitelist_db_path is None:
            return None
        db = SQLiteDatabase(self.whitelist_db_path)
        schema_path = Path(__file__).resolve().parents[3] / "res" / "schema" / "system_runtime_db_schema.sql"
        if schema_path.exists():
            db.execute_script_file(schema_path)
        return db

    def _apply_persisted_plugin_statuses(self) -> None:
        db = self._system_db()
        if db is None:
            return
        for registration in self.registry.list_registrations():
            plugin_id = registration.manifest.plugin_id
            row = db.fetch_one(
                "SELECT status FROM installed_plugin_snapshots WHERE plugin_id = ?",
                (plugin_id,),
            )
            if row and row.get("status") in {"loaded", "disabled"}:
                registration.record.status = str(row["status"])

    def _sync_installed_plugin_snapshots(self) -> None:
        for plugin in self.list_plugins():
            self._upsert_installed_plugin_snapshot(plugin)

    def _upsert_installed_plugin_snapshot(self, plugin: dict[str, Any]) -> None:
        db = self._system_db()
        if db is None:
            return
        now = datetime.utcnow().isoformat()
        plugin_id = str(plugin.get("plugin_id") or "")
        if not plugin_id:
            return
        db.execute(
            """
            INSERT INTO installed_plugin_snapshots (
                plugin_id, display_name, platform_id, installed_version, source_type,
                install_root, entrypoint, capabilities_json, manifest_json, status,
                scanned_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(plugin_id) DO UPDATE SET
                display_name = excluded.display_name,
                platform_id = excluded.platform_id,
                installed_version = excluded.installed_version,
                source_type = excluded.source_type,
                install_root = excluded.install_root,
                entrypoint = excluded.entrypoint,
                capabilities_json = excluded.capabilities_json,
                manifest_json = excluded.manifest_json,
                status = excluded.status,
                scanned_at = excluded.scanned_at,
                updated_at = excluded.updated_at
            """,
            (
                plugin_id,
                str(plugin.get("name") or plugin_id),
                plugin.get("platform"),
                plugin.get("version"),
                plugin.get("source_type"),
                str(plugin.get("root_path") or plugin.get("source_path") or ""),
                str(plugin.get("manifest_path") or ""),
                json.dumps(plugin.get("manifest_capabilities") or [], ensure_ascii=False),
                json.dumps(plugin, ensure_ascii=False, default=str),
                str(plugin.get("status") or "loaded"),
                now,
                now,
            ),
        )

    def _mark_plugin_uninstalled(self, plugin_id: str, removed_path: Path) -> None:
        db = self._system_db()
        if db is None:
            return
        now = datetime.utcnow().isoformat()
        db.execute(
            """
            UPDATE installed_plugin_snapshots
            SET status = ?, install_root = ?, updated_at = ?
            WHERE plugin_id = ?
            """,
            ("uninstalled", str(removed_path), now, plugin_id),
        )

    def _build_marketplace_card(self, plugin: dict[str, Any]) -> dict[str, Any]:
        plugin_id = str(plugin.get("plugin_id") or "")
        status = str(plugin.get("status") or "unknown")
        version = str(plugin.get("version") or "0.0.0")
        return {
            "plugin_id": plugin_id,
            "name": plugin.get("name") or plugin_id,
            "display_name": plugin.get("name") or plugin_id,
            "description": plugin.get("description") or f"Local plugin for {plugin.get('platform') or 'unknown platform'}",
            "platform": plugin.get("platform"),
            "version": version,
            "latest_version": version,
            "installed": True,
            "enabled": status == "loaded",
            "status": status,
            "source_id": "local",
            "source_type": plugin.get("source_type") or "directory",
            "source_path": str(plugin.get("source_path") or ""),
            "capabilities": plugin.get("manifest_capabilities") or [],
            "has_update": False,
            "install_action": "installed",
        }

    def _record_update_check(self, plugin: dict[str, Any]) -> dict[str, Any]:
        db = self._system_db()
        plugin_id = str(plugin.get("plugin_id") or "")
        version = str(plugin.get("version") or "0.0.0")
        now = datetime.utcnow().isoformat()
        result = {
            "plugin_id": plugin_id,
            "installed_version": version,
            "latest_version": version,
            "has_update": False,
            "status": "up_to_date",
            "checked_at": now,
        }
        if db is not None and plugin_id:
            db.execute(
                """
                INSERT INTO plugin_update_checks (
                    check_id, plugin_id, installed_version, latest_version,
                    has_update, severity, status, detail_json, checked_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    plugin_id,
                    version,
                    version,
                    0,
                    "none",
                    "up_to_date",
                    json.dumps(result, ensure_ascii=False),
                    now,
                ),
            )
        return result

    def _log_plugin_operation(
        self,
        plugin_id: str,
        operation_type: str,
        result_status: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        db = self._system_db()
        if db is None:
            return
        db.execute(
            """
            INSERT INTO plugin_operation_logs (
                log_id, plugin_id, operation_type, source_uri, result_status,
                payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                plugin_id,
                operation_type,
                "local",
                result_status,
                json.dumps(payload or {}, ensure_ascii=False, default=str),
                datetime.utcnow().isoformat(),
            ),
        )
