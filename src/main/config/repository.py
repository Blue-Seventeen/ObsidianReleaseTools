from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from src.main.config.loader import (
    bootstrap_config_environment,
    build_global_config_view,
    get_default_config_store_path,
    get_resource_root,
    load_config_payload,
    save_config_payload,
    split_global_config_payload,
)
from src.main.config.merger import deep_merge_dicts
from src.main.config.schema import get_project_root


class ConfigRepository:
    def __init__(self, file_path: Path | None = None, *, root_path: Path | None = None) -> None:
        inferred_root = None
        if root_path is None and file_path is not None:
            try:
                inferred_root = Path(file_path).resolve().parents[2]
            except IndexError:
                inferred_root = Path(file_path).resolve().parent

        self.root_path = get_project_root(root_path or inferred_root)
        self.legacy_store_path = Path(file_path) if file_path is not None else get_default_config_store_path(self.root_path)

    def _ensure_bootstrapped(self) -> None:
        bootstrap_config_environment(self.root_path, legacy_store_path=self.legacy_store_path)

    def _default_payload(self) -> dict[str, Any]:
        return {
            "global_config": {},
            "plugin_configs": {},
        }

    def load(self) -> dict[str, Any]:
        self._ensure_bootstrapped()
        return {
            "global_config": self.read_global_config(),
            "plugin_configs": self.list_plugin_configs(),
        }

    def save(self, payload: Mapping[str, Any]) -> None:
        self._ensure_bootstrapped()
        global_config = dict(payload.get("global_config") or {})
        plugin_configs = dict(payload.get("plugin_configs") or {})
        self.write_global_config(global_config)
        for plugin_id, config in plugin_configs.items():
            self.write_plugin_config(str(plugin_id), dict(config or {}))

    def read_global_config(self) -> dict[str, Any]:
        self._ensure_bootstrapped()
        return build_global_config_view(
            app_payload=load_config_payload("app.json", root_path=self.root_path),
            settings_payload=load_config_payload("settings.json", root_path=self.root_path),
            policies_payload=load_config_payload("policies.json", root_path=self.root_path),
            root_path=self.root_path,
            resource_root=get_resource_root(self.root_path),
        )

    def write_global_config(self, payload: Mapping[str, Any]) -> None:
        self._ensure_bootstrapped()
        per_file_payloads = split_global_config_payload(payload, root_path=self.root_path)
        for file_name, file_payload in per_file_payloads.items():
            save_config_payload(file_name, file_payload, root_path=self.root_path)

    def read_plugin_config(self, plugin_id: str) -> dict[str, Any]:
        self._ensure_bootstrapped()
        plugins_payload = load_config_payload("plugins.json", root_path=self.root_path)
        plugins = dict(plugins_payload.get("plugins") or {})
        entry = dict(plugins.get(str(plugin_id), {}) or {})
        settings = dict(entry.get("settings") or {})
        advanced = dict(entry.get("advanced") or {})
        merged = deep_merge_dicts(settings, {"advanced": advanced} if advanced else None)
        return deepcopy(merged)

    def write_plugin_config(self, plugin_id: str, payload: Mapping[str, Any]) -> None:
        self._ensure_bootstrapped()
        normalized_plugin_id = str(plugin_id or "").strip()
        if not normalized_plugin_id:
            raise ValueError("plugin_id is required")

        plugins_payload = load_config_payload("plugins.json", root_path=self.root_path)
        plugins = dict(plugins_payload.get("plugins") or {})
        entry = dict(plugins.get(normalized_plugin_id) or {})

        settings_patch = dict(payload or {})
        advanced_patch = settings_patch.pop("advanced", None)

        entry["enabled"] = bool(entry.get("enabled", True))
        entry["settings"] = deep_merge_dicts(entry.get("settings"), settings_patch)
        if advanced_patch is not None:
            entry["advanced"] = deep_merge_dicts(entry.get("advanced"), advanced_patch if isinstance(advanced_patch, Mapping) else {"value": advanced_patch})

        plugins[normalized_plugin_id] = entry
        plugins_payload["plugins"] = plugins
        save_config_payload("plugins.json", plugins_payload, root_path=self.root_path)

    def list_plugin_configs(self) -> dict[str, dict[str, Any]]:
        self._ensure_bootstrapped()
        plugins_payload = load_config_payload("plugins.json", root_path=self.root_path)
        plugins = dict(plugins_payload.get("plugins") or {})
        result: dict[str, dict[str, Any]] = {}
        for plugin_id in plugins:
            result[plugin_id] = self.read_plugin_config(plugin_id)
        return result
