"""In-memory registry for loaded plugins and their derived metadata."""

from __future__ import annotations

from collections import defaultdict

from src.main.common.enums import PluginStatus
from src.main.common.errors import ConflictError, NotFoundError
from src.main.common.models import PluginRecord

from src.main.plugin_manager.contracts import LoadedPluginBundle, PluginLoadFailure, PluginRegistration


class PluginRegistry:
    """Keep loaded plugin instances and lookup metadata in memory."""

    def __init__(self) -> None:
        self._registrations: dict[str, PluginRegistration] = {}
        self._plugins: dict[str, object] = {}
        self._failures: list[PluginLoadFailure] = []
        self._capability_index: dict[str, list[str]] = {}

    def clear(self) -> None:
        self._registrations.clear()
        self._plugins.clear()
        self._failures = []
        self._capability_index = {}

    def replace_all(self, bundles: list[LoadedPluginBundle], failures: list[PluginLoadFailure]) -> None:
        self.clear()
        for bundle in bundles:
            self.register(bundle)
        self._failures = list(failures)

    def register(self, bundle: LoadedPluginBundle) -> None:
        plugin_id = bundle.registration.manifest.plugin_id
        if plugin_id in self._registrations:
            raise ConflictError(
                f"Plugin '{plugin_id}' is already registered.",
                details={"plugin_id": plugin_id},
            )

        self._registrations[plugin_id] = bundle.registration
        self._plugins[plugin_id] = bundle.plugin
        self._rebuild_capability_index()

    def list_registrations(self) -> list[PluginRegistration]:
        return sorted(self._registrations.values(), key=lambda item: item.manifest.plugin_id.lower())

    def list_plugin_records(self) -> list[PluginRecord]:
        return [registration.record for registration in self.list_registrations()]

    def list_failures(self) -> list[PluginLoadFailure]:
        return list(self._failures)

    def get_registration(self, plugin_id: str) -> PluginRegistration:
        registration = self._registrations.get(plugin_id)
        if registration is None:
            raise NotFoundError(
                f"Plugin '{plugin_id}' was not found in the registry.",
                details={"plugin_id": plugin_id},
            )
        return registration

    def get_plugin_record(self, plugin_id: str) -> PluginRecord:
        return self.get_registration(plugin_id).record

    def get_plugin(self, plugin_id: str, *, include_disabled: bool = False):
        registration = self.get_registration(plugin_id)
        if not include_disabled and registration.record.status == PluginStatus.DISABLED.value:
            raise ConflictError(
                f"Plugin '{plugin_id}' is currently disabled.",
                details={"plugin_id": plugin_id},
            )
        return self._plugins[plugin_id]

    def get_capabilities(self, plugin_id: str) -> dict[str, object]:
        return dict(self.get_registration(plugin_id).capabilities)

    def get_config_schema(self, plugin_id: str) -> dict[str, object]:
        return dict(self.get_registration(plugin_id).config_schema)

    def get_account_schema(self, plugin_id: str) -> dict[str, object]:
        return dict(self.get_registration(plugin_id).account_schema)

    def get_style_templates(self, plugin_id: str) -> dict[str, object]:
        return dict(self.get_registration(plugin_id).style_templates)

    def get_publish_schema(self, plugin_id: str) -> dict[str, object]:
        return dict(self.get_registration(plugin_id).publish_schema)

    def get_capability_index(self) -> dict[str, list[str]]:
        return {name: list(plugin_ids) for name, plugin_ids in self._capability_index.items()}

    def find_by_capability(self, capability_name: str) -> list[PluginRegistration]:
        plugin_ids = self._capability_index.get(capability_name, [])
        return [self._registrations[plugin_id] for plugin_id in plugin_ids]

    def disable(self, plugin_id: str) -> PluginRegistration:
        registration = self.get_registration(plugin_id)
        registration.record.status = PluginStatus.DISABLED.value
        return registration

    def enable(self, plugin_id: str) -> PluginRegistration:
        registration = self.get_registration(plugin_id)
        registration.record.status = PluginStatus.LOADED.value
        return registration

    def _rebuild_capability_index(self) -> None:
        index: defaultdict[str, set[str]] = defaultdict(set)
        for plugin_id, registration in self._registrations.items():
            for capability_name in self._iter_capability_names(registration):
                index[capability_name].add(plugin_id)

        self._capability_index = {
            name: sorted(plugin_ids)
            for name, plugin_ids in sorted(index.items(), key=lambda item: item[0].lower())
        }

    def _iter_capability_names(self, registration: PluginRegistration):
        seen: set[str] = set()

        for capability_name in registration.manifest_capabilities:
            if capability_name not in seen:
                seen.add(capability_name)
                yield capability_name

        for capability_name in registration.capabilities.keys():
            if capability_name not in seen:
                seen.add(capability_name)
                yield capability_name
