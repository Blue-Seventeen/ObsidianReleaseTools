from __future__ import annotations

import json
from copy import deepcopy
from typing import Any, Mapping


def validate_plugin_id(plugin_id: str) -> str:
    normalized = str(plugin_id or "").strip()
    if not normalized:
        raise ValueError("plugin_id is required")
    return normalized


def validate_account_id(account_id: str) -> str:
    normalized = str(account_id or "").strip()
    if not normalized:
        raise ValueError("account_id is required")
    return normalized


def validate_json_mapping(value: Mapping[str, Any] | None, field_name: str) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")

    normalized = deepcopy(dict(value))
    try:
        json.dumps(normalized, ensure_ascii=False)
    except TypeError as exc:
        raise TypeError(f"{field_name} must be JSON serializable") from exc
    return normalized


def validate_display_name(display_name: str | None) -> str:
    return str(display_name or "").strip()
