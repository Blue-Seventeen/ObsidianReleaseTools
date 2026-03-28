from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any


def deep_merge_dicts(*mappings: Mapping[str, Any] | None) -> dict[str, Any]:
    merged: dict[str, Any] = {}

    for mapping in mappings:
        if not mapping:
            continue
        for key, value in mapping.items():
            existing = merged.get(key)
            if isinstance(existing, dict) and isinstance(value, Mapping):
                merged[key] = deep_merge_dicts(existing, value)
                continue
            if isinstance(value, Mapping):
                merged[key] = deep_merge_dicts(value)
                continue
            merged[key] = deepcopy(value)

    return merged


def merge_runtime_config(
    *,
    plugin_id: str,
    global_config: Mapping[str, Any] | None = None,
    plugin_config: Mapping[str, Any] | None = None,
    account_config: Mapping[str, Any] | None = None,
    credentials: Mapping[str, Any] | None = None,
    overrides: Mapping[str, Any] | None = None,
    account_id: str = "",
    display_name: str = "",
    is_default: bool | None = None,
) -> dict[str, Any]:
    merged_payload = deep_merge_dicts(
        global_config,
        plugin_config,
        account_config,
        credentials,
        overrides,
    )

    global_values = dict(global_config or {})
    if "browser_path" not in merged_payload and global_values.get("default_browser_path"):
        merged_payload["browser_path"] = global_values["default_browser_path"]
    if "attachment_directory_path" not in merged_payload and global_values.get("attachment_path"):
        merged_payload["attachment_directory_path"] = global_values["attachment_path"]

    runtime_config = {
        "plugin_id": plugin_id,
        "account_id": account_id,
        "display_name": display_name,
        "global_config": deep_merge_dicts(global_config),
        "plugin_config": deep_merge_dicts(plugin_config),
        "account_config": deep_merge_dicts(account_config),
        "credentials": deep_merge_dicts(credentials),
        "overrides": deep_merge_dicts(overrides),
    }
    runtime_config.update(merged_payload)

    if is_default is not None:
        runtime_config["is_default"] = is_default
    return runtime_config
