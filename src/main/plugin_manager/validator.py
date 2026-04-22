"""Validation helpers for plugin manifests and runtime entry objects."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.main.common.errors import PluginLoadError, ValidationError

from src.main.plugin_manager.contracts import (
    PluginManifest,
    PluginValidationSnapshot,
    REQUIRED_PLUGIN_METHODS,
    normalize_entry_path,
)


def validate_manifest(payload: Any, *, manifest_path: Path | None = None) -> PluginManifest:
    """Validate raw ``manifest.json`` payloads."""

    if not isinstance(payload, Mapping):
        raise ValidationError(
            "Plugin manifest must be a JSON object.",
            details={"manifest_path": str(manifest_path) if manifest_path else None},
        )

    plugin_id = _require_non_empty_string(payload, "id")
    name = _require_non_empty_string(payload, "name")
    version = _require_non_empty_string(payload, "version")
    platform = _require_non_empty_string(payload, "platform")
    entry = _require_safe_entry(payload, manifest_path=manifest_path)
    capabilities = _require_string_list(payload, "capabilities")

    interface_version = _optional_non_empty_string(payload, "interface_version")
    min_platform_version = _optional_non_empty_string(payload, "min_platform_version")

    if not plugin_id.startswith("plugin-"):
        raise ValidationError(
            "Plugin manifest field 'id' must start with 'plugin-'.",
            details={
                "manifest_path": str(manifest_path) if manifest_path else None,
                "plugin_id": plugin_id,
            },
        )

    return PluginManifest(
        plugin_id=plugin_id,
        name=name,
        version=version,
        platform=platform,
        entry=entry,
        capabilities=capabilities,
        interface_version=interface_version,
        min_platform_version=min_platform_version,
        raw=dict(payload),
    )


def validate_plugin_instance(plugin: Any, *, manifest: PluginManifest) -> PluginValidationSnapshot:
    """Validate a plugin object returned by ``get_plugin()``."""

    missing_methods = [
        method_name
        for method_name in REQUIRED_PLUGIN_METHODS
        if not callable(getattr(plugin, method_name, None))
    ]
    if missing_methods:
        raise PluginLoadError(
            f"Plugin '{manifest.plugin_id}' does not implement the required platform methods.",
            details={
                "plugin_id": manifest.plugin_id,
                "missing_methods": missing_methods,
            },
        )

    runtime_manifest = _validate_runtime_manifest(
        _call_plugin_method(plugin, "get_manifest", manifest.plugin_id),
        manifest=manifest,
    )
    capabilities = _validate_dict_payload(
        _call_plugin_method(plugin, "get_capabilities", manifest.plugin_id),
        method_name="get_capabilities",
        plugin_id=manifest.plugin_id,
    )
    config_schema = _validate_dict_payload(
        _call_plugin_method(plugin, "get_config_schema", manifest.plugin_id),
        method_name="get_config_schema",
        plugin_id=manifest.plugin_id,
    )
    account_schema = _validate_dict_payload(
        _call_plugin_method(plugin, "get_account_schema", manifest.plugin_id),
        method_name="get_account_schema",
        plugin_id=manifest.plugin_id,
    )
    style_templates = _validate_dict_payload(
        _call_plugin_method(plugin, "get_style_templates", manifest.plugin_id),
        method_name="get_style_templates",
        plugin_id=manifest.plugin_id,
    )
    publish_schema = _validate_dict_payload(
        _call_plugin_method(plugin, "get_publish_schema", manifest.plugin_id),
        method_name="get_publish_schema",
        plugin_id=manifest.plugin_id,
    )

    return PluginValidationSnapshot(
        runtime_manifest=runtime_manifest,
        capabilities=capabilities,
        config_schema=config_schema,
        account_schema=account_schema,
        style_templates=style_templates,
        publish_schema=publish_schema,
    )


def _call_plugin_method(plugin: Any, method_name: str, plugin_id: str) -> Any:
    method = getattr(plugin, method_name)
    try:
        return method()
    except Exception as exc:
        raise PluginLoadError(
            f"Plugin '{plugin_id}' failed while calling {method_name}().",
            details={
                "plugin_id": plugin_id,
                "method": method_name,
                "error": repr(exc),
            },
        ) from exc


def _validate_runtime_manifest(payload: Any, *, manifest: PluginManifest) -> dict[str, Any]:
    runtime_manifest = _validate_dict_payload(
        payload,
        method_name="get_manifest",
        plugin_id=manifest.plugin_id,
    )
    required_fields = {
        "id": manifest.plugin_id,
        "platform": manifest.platform,
        "version": manifest.version,
        "entry": manifest.entry,
    }
    for field_name, expected_value in required_fields.items():
        actual_value = runtime_manifest.get(field_name)
        if not isinstance(actual_value, str) or not actual_value.strip():
            raise PluginLoadError(
                f"Plugin '{manifest.plugin_id}' returned an invalid runtime manifest.",
                details={
                    "plugin_id": manifest.plugin_id,
                    "field": field_name,
                    "reason": "missing_or_empty",
                },
            )

        if field_name == "entry":
            actual_normalized = normalize_entry_path(actual_value).as_posix()
            expected_normalized = manifest.entry_path.as_posix()
            if actual_normalized != expected_normalized:
                raise PluginLoadError(
                    f"Plugin '{manifest.plugin_id}' runtime manifest does not match manifest.json.",
                    details={
                        "plugin_id": manifest.plugin_id,
                        "field": field_name,
                        "expected": expected_normalized,
                        "actual": actual_normalized,
                    },
                )
            continue

        if actual_value.strip() != expected_value:
            raise PluginLoadError(
                f"Plugin '{manifest.plugin_id}' runtime manifest does not match manifest.json.",
                details={
                    "plugin_id": manifest.plugin_id,
                    "field": field_name,
                    "expected": expected_value,
                    "actual": actual_value.strip(),
                },
            )

    return dict(runtime_manifest)


def _validate_dict_payload(payload: Any, *, method_name: str, plugin_id: str) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise PluginLoadError(
            f"Plugin '{plugin_id}' returned an invalid payload from {method_name}().",
            details={
                "plugin_id": plugin_id,
                "method": method_name,
                "expected_type": "object",
                "actual_type": type(payload).__name__,
            },
        )
    return dict(payload)


def _require_non_empty_string(payload: Mapping[str, Any], field_name: str) -> str:
    value = payload.get(field_name)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"Plugin manifest field '{field_name}' must be a non-empty string.",
            details={"field": field_name},
        )
    return value.strip()


def _optional_non_empty_string(payload: Mapping[str, Any], field_name: str) -> str | None:
    value = payload.get(field_name)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"Plugin manifest field '{field_name}' must be a non-empty string when provided.",
            details={"field": field_name},
        )
    return value.strip()


def _require_string_list(payload: Mapping[str, Any], field_name: str) -> list[str]:
    value = payload.get(field_name)
    if not isinstance(value, list):
        raise ValidationError(
            f"Plugin manifest field '{field_name}' must be a list of strings.",
            details={"field": field_name},
        )

    items: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise ValidationError(
                f"Plugin manifest field '{field_name}' must contain only non-empty strings.",
                details={"field": field_name, "index": index},
            )
        items.append(item.strip())
    return items


def _require_safe_entry(payload: Mapping[str, Any], *, manifest_path: Path | None = None) -> str:
    entry = _require_non_empty_string(payload, "entry")
    entry_path = normalize_entry_path(entry)
    if entry_path.is_absolute() or any(part == ".." for part in entry_path.parts):
        raise ValidationError(
            "Plugin manifest field 'entry' must be a safe relative path inside the plugin root.",
            details={
                "field": "entry",
                "entry": entry,
                "manifest_path": str(manifest_path) if manifest_path else None,
            },
        )
    return entry_path.as_posix()
