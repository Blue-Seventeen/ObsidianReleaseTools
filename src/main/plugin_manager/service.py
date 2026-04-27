"""High-level facade used by the platform side to manage plugins."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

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
        return self.registry.disable(plugin_id).to_summary()

    def enable_plugin(self, plugin_id: str) -> dict[str, Any]:
        return self.registry.enable(plugin_id).to_summary()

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
        return removed_path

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
