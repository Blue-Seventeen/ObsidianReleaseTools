from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from src.main.config.loader import load_default_platform_config, normalize_platform_config
from src.main.config.merger import deep_merge_dicts, merge_runtime_config
from src.main.config.repository import ConfigRepository
from src.main.config.schema import get_project_root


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

    def get_global_config(self) -> dict[str, Any]:
        defaults = load_default_platform_config(root_path=self.root_path).to_dict()
        merged = deep_merge_dicts(defaults, self.repository.read_global_config())
        return normalize_platform_config(merged, root_path=self.root_path).to_dict()

    def update_global_config(self, payload: Mapping[str, Any] | Any) -> dict[str, Any]:
        current = self.repository.read_global_config()
        merged = deep_merge_dicts(current, _coerce_mapping(payload))
        normalized = normalize_platform_config(merged, root_path=self.root_path).to_dict()
        self.repository.write_global_config(normalized)
        return self.get_global_config()

    def get_plugin_config(self, plugin_id: str) -> dict[str, Any]:
        return self.repository.read_plugin_config(_normalize_plugin_id(plugin_id))

    def update_plugin_config(self, plugin_id: str, payload: Mapping[str, Any] | Any) -> dict[str, Any]:
        normalized_plugin_id = _normalize_plugin_id(plugin_id)
        current = self.repository.read_plugin_config(normalized_plugin_id)
        merged = deep_merge_dicts(current, _coerce_mapping(payload))
        self.repository.write_plugin_config(normalized_plugin_id, merged)
        return self.get_plugin_config(normalized_plugin_id)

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
