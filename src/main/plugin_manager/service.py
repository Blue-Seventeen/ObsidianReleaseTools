"""High-level facade used by the platform side to manage plugins."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.main.plugin_manager.installer import PluginInstaller
from src.main.plugin_manager.loader import PluginLoader
from src.main.plugin_manager.registry import PluginRegistry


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
        auto_refresh: bool = False,
    ) -> None:
        self.plugins_root = Path(plugins_root)
        self.cache_root = Path(cache_root)
        self.loader = loader or PluginLoader(self.plugins_root, self.cache_root)
        self.registry = registry or PluginRegistry()
        self.installer = installer or PluginInstaller(self.plugins_root)

        if auto_refresh:
            self.refresh()

    def refresh(self) -> dict[str, Any]:
        """Rescan the plugins root and rebuild the in-memory registry."""

        bundles, failures = self.loader.load_all()
        self.registry.replace_all(bundles, failures)
        return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        """Return a serializable view of the current registry state."""

        return {
            "plugins": self.list_plugins(),
            "failures": self.list_failures(),
            "capability_index": self.registry.get_capability_index(),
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

    def uninstall_plugin(self, plugin_id: str) -> Path:
        registration = self.registry.get_registration(plugin_id)
        removed_path = self.installer.uninstall(registration.source.source_path)
        self.refresh()
        return removed_path
