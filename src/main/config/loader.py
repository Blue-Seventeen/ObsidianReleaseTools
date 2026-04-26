from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from src.main.config.catalog import (
    get_default_config_payload,
    get_supported_config_files,
    get_template_payload,
)
from src.main.config.merger import deep_merge_dicts
from src.main.config.schema import DEFAULT_MARKER_NAME, PlatformConfig, get_project_root, get_resource_root


TEMPLATE_METADATA_KEYS = {
    "description",
    "fields",
    "init_policy",
    "target_file",
    "template_version",
}


def get_config_root(root_path: Path | None = None) -> Path:
    return get_resource_root(root_path) / "config"


def get_template_config_root(root_path: Path | None = None) -> Path:
    return get_resource_root(root_path) / "template_config"


def get_default_config_store_path(root_path: Path | None = None) -> Path:
    """Return the legacy monolithic platform config path.

    New writes go to ``res/config/*.json``. This path is read only for import
    compatibility with older workspaces.
    """

    root = get_project_root(root_path)
    return get_resource_root(root) / "runtime" / "platform_config.json"


def _read_json_file(file_path: Path, *, fallback: Mapping[str, Any] | None = None) -> dict[str, Any]:
    if not file_path.exists():
        return deepcopy(dict(fallback or {}))

    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deepcopy(dict(fallback or {}))

    if not isinstance(payload, dict):
        return deepcopy(dict(fallback or {}))
    return payload


def _write_json_file(file_path: Path, payload: Mapping[str, Any]) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    temp_file = file_path.with_suffix(f"{file_path.suffix}.tmp")
    temp_file.write_bytes(
        (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    temp_file.replace(file_path)


def _set_nested_value(payload: dict[str, Any], path: str, value: Any) -> None:
    current = payload
    parts = path.split(".")
    for part in parts[:-1]:
        next_value = current.get(part)
        if not isinstance(next_value, dict):
            next_value = {}
            current[part] = next_value
        current = next_value
    current[parts[-1]] = deepcopy(value)


def _filter_own_fields(payload: dict[str, Any] | Any) -> dict[str, Any]:
    """Recursively filter out __own_* metadata fields and __system_path_placeholders from config payload.

    These fields are used for documentation and validation in template files
    but should not be present in the actual runtime configuration.

    Special handling for __system_path_placeholders: This is a documentation-only section
    that explains path placeholder variables used in configuration values.
    """
    if not isinstance(payload, dict):
        return payload

    filtered = {}
    for key, value in payload.items():
        # Skip metadata fields and documentation sections
        if key.startswith("__own_") or key == "__system_path_placeholders":
            continue
        if isinstance(value, dict):
            filtered[key] = _filter_own_fields(value)
        elif isinstance(value, list):
            # Recursively filter dicts within the list
            filtered[key] = [_filter_own_fields(item) if isinstance(item, dict) else deepcopy(item) for item in value]
        else:
            filtered[key] = deepcopy(value)
    return filtered


def _build_config_payload_from_template(template_payload: Mapping[str, Any]) -> dict[str, Any]:
    """Build a runtime config payload from either supported template shape.

    Runtime files under ``res/config`` must contain only effective values. Older
    declarative templates keep defaults in ``fields``; newer nested templates
    keep documentation in ``__own_*`` keys. Both forms are stripped here before
    config files are created or merged.
    """
    if not isinstance(template_payload, Mapping):
        return {}

    payload = dict(template_payload or {})
    field_defaults: dict[str, Any] = {}
    fields = payload.get("fields")
    if isinstance(fields, list):
        for field in fields:
            if not isinstance(field, Mapping):
                continue
            path = str(field.get("path") or "").strip()
            if not path or "default" not in field:
                continue
            _set_nested_value(field_defaults, path, field.get("default"))

    nested_defaults = {
        key: value
        for key, value in payload.items()
        if key not in TEMPLATE_METADATA_KEYS
    }
    return deep_merge_dicts(field_defaults, _filter_own_fields(nested_defaults))


def _ensure_template_file(root_path: Path, file_name: str) -> Path:
    """Ensure the template file exists. Create from builtin template only if missing.

    For the new format (nested with __own_* fields), we only create the template
    if it doesn't exist. We don't auto-update existing templates to preserve
    user customizations.
    """
    template_root = get_template_config_root(root_path)
    template_root.mkdir(parents=True, exist_ok=True)
    template_path = template_root / file_name.replace(".json", ".template.json")

    # If template already exists, don't modify it
    if template_path.exists():
        return template_path

    # Create from builtin template (only first time)
    builtin_template = get_template_payload(file_name)

    # Check if builtin template uses old format (has "fields" key)
    # If so, it's already in the correct format for _ensure_config_file
    _write_json_file(template_path, builtin_template)
    return template_path


def _ensure_config_file(root_path: Path, file_name: str) -> Path:
    config_root = get_config_root(root_path)
    config_root.mkdir(parents=True, exist_ok=True)
    config_path = config_root / file_name

    template_path = _ensure_template_file(root_path, file_name)
    template_payload = _read_json_file(template_path, fallback=get_template_payload(file_name))
    default_payload = _build_config_payload_from_template(template_payload)
    if not default_payload:
        default_payload = get_default_config_payload(file_name)

    if not config_path.exists():
        _write_json_file(config_path, default_payload)
        return config_path

    stored_payload = _read_json_file(config_path)
    merged_payload = deep_merge_dicts(default_payload, stored_payload)
    if merged_payload != stored_payload:
        _write_json_file(config_path, merged_payload)
    return config_path


def bootstrap_config_environment(
    root_path: Path | None = None,
    *,
    legacy_store_path: Path | None = None,
) -> None:
    root = get_project_root(root_path)
    config_root = get_config_root(root)
    had_managed_files = any((config_root / file_name).exists() for file_name in get_supported_config_files())
    for file_name in get_supported_config_files():
        _ensure_config_file(root, file_name)
    if not had_managed_files:
        migrate_legacy_platform_config(root, legacy_store_path=legacy_store_path)


def load_config_payload(file_name: str, *, root_path: Path | None = None) -> dict[str, Any]:
    root = get_project_root(root_path)
    bootstrap_config_environment(root)
    config_path = get_config_root(root) / file_name
    return _read_json_file(config_path, fallback=get_default_config_payload(file_name))


def save_config_payload(file_name: str, payload: Mapping[str, Any], *, root_path: Path | None = None) -> dict[str, Any]:
    root = get_project_root(root_path)
    bootstrap_config_environment(root)
    config_path = get_config_root(root) / file_name
    default_payload = get_default_config_payload(file_name)
    # Filter out __own_* metadata fields from incoming payload before merging
    filtered_payload = _filter_own_fields(dict(payload or {}))
    normalized_payload = deep_merge_dicts(default_payload, filtered_payload)
    _write_json_file(config_path, normalized_payload)
    return normalized_payload


def _normalize_bool(value: Any, *, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    return default


def _normalize_path(value: Any, *, base_path: Path, relative_base: Path | None = None) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    candidate = Path(text)
    if not candidate.is_absolute():
        candidate = (relative_base or base_path) / candidate
    return str(candidate.resolve(strict=False))


def _build_default_global_config_payload(root_path: Path | None = None) -> dict[str, Any]:
    root = get_project_root(root_path)
    resource_root = get_resource_root(root)
    app_payload = get_default_config_payload("app.json")
    settings_payload = get_default_config_payload("settings.json")
    policies_payload = get_default_config_payload("policies.json")
    return build_global_config_view(
        app_payload=app_payload,
        settings_payload=settings_payload,
        policies_payload=policies_payload,
        root_path=root,
        resource_root=resource_root,
    )


def load_default_platform_config(root_path: Path | None = None) -> PlatformConfig:
    return PlatformConfig.from_mapping(_build_default_global_config_payload(root_path), root_path=root_path)


def normalize_platform_config(
    payload: Mapping[str, Any] | None = None,
    *,
    root_path: Path | None = None,
) -> PlatformConfig:
    return PlatformConfig.from_mapping(payload, root_path=root_path)


def build_global_config_view(
    *,
    app_payload: Mapping[str, Any],
    settings_payload: Mapping[str, Any],
    policies_payload: Mapping[str, Any],
    root_path: Path,
    resource_root: Path | None = None,
) -> dict[str, Any]:
    resource_dir = resource_root or get_resource_root(root_path)
    root = get_project_root(root_path)

    app_data = deepcopy(dict(app_payload or {}))
    settings_data = deepcopy(dict(settings_payload or {}))
    policies_data = deepcopy(dict(policies_payload or {}))

    storage = deep_merge_dicts(
        app_data.get("storage") if isinstance(app_data.get("storage"), Mapping) else None,
        settings_data.get("storage") if isinstance(settings_data.get("storage"), Mapping) else None,
    )
    security = deep_merge_dicts(
        app_data.get("security") if isinstance(app_data.get("security"), Mapping) else None,
        settings_data.get("security") if isinstance(settings_data.get("security"), Mapping) else None,
    )
    general = deep_merge_dicts(settings_data.get("general") if isinstance(settings_data.get("general"), Mapping) else None)
    editor = deep_merge_dicts(settings_data.get("editor") if isinstance(settings_data.get("editor"), Mapping) else None)
    appearance = deep_merge_dicts(settings_data.get("appearance") if isinstance(settings_data.get("appearance"), Mapping) else None)
    advanced = deep_merge_dicts(settings_data.get("advanced") if isinstance(settings_data.get("advanced"), Mapping) else None)

    policy_notifications = deep_merge_dicts(
        policies_data.get("notifications") if isinstance(policies_data.get("notifications"), Mapping) else None
    )
    settings_notifications = deep_merge_dicts(
        settings_data.get("notifications") if isinstance(settings_data.get("notifications"), Mapping) else None
    )

    notifications = deep_merge_dicts(settings_notifications)
    desktop_settings = notifications.setdefault("desktop", {})
    if "enabled" not in desktop_settings and "desktop_enabled" in policy_notifications:
        desktop_settings["enabled"] = _normalize_bool(policy_notifications.get("desktop_enabled"))

    email_settings = notifications.setdefault("email", {})
    if "enabled" not in email_settings and "email_enabled" in policy_notifications:
        email_settings["enabled"] = _normalize_bool(policy_notifications.get("email_enabled"))

    webhook_settings = notifications.setdefault("webhook", {})
    if "enabled" not in webhook_settings and "webhook_enabled" in policy_notifications:
        webhook_settings["enabled"] = _normalize_bool(policy_notifications.get("webhook_enabled"))

    if "quiet_hours" in policy_notifications:
        notifications["quiet_hours"] = deep_merge_dicts(policy_notifications.get("quiet_hours"), notifications.get("quiet_hours"))

    # Retention settings (from policies.json)
    retention_data = policies_data.get("retention") if isinstance(policies_data.get("retention"), Mapping) else {}
    audit_log_days = retention_data.get("audit_log_days", 30)
    audit_log_max_size_mb = retention_data.get("audit_log_max_size_mb", 10)

    # Kept as "runtime_path" for frontend/API compatibility, but the canonical
    # non-database runtime-state directory is now res/state. Databases are
    # stored under res/db or the active vault .hack3rxPublisher/.
    runtime_path = str((resource_dir / "state").resolve(strict=False))
    plugin_scan_path = _normalize_path(storage.get("plugin_scan_path"), base_path=root) or str((root / "plugins").resolve(strict=False))
    platform_draft_vault_path = (
        _normalize_path(storage.get("platform_draft_vault_path"), base_path=root)
        or str((resource_dir / "vaults" / "platform_drafts").resolve(strict=False))
    )
    default_browser_path = _normalize_path(storage.get("default_browser_path"), base_path=root) or "{系统根路径}/lib/GoogleChromePortable@142.0.7444.135/GoogleChromePortable.exe"
    vault_path = _normalize_path(storage.get("vault_path"), base_path=root)
    attachment_base = Path(vault_path) if vault_path else root
    attachment_path = _normalize_path(storage.get("attachment_path"), base_path=root, relative_base=attachment_base)

    general.setdefault("article_marker_enabled", True)
    general.setdefault("article_marker_name", DEFAULT_MARKER_NAME)
    marker_name = str(general.get("article_marker_name") or DEFAULT_MARKER_NAME).strip() or DEFAULT_MARKER_NAME
    if not _normalize_bool(general.get("article_marker_enabled"), default=True):
        marker_name = ""

    # Build flattened view for frontend compatibility
    # General settings
    article_marker_enabled = _normalize_bool(general.get("article_marker_enabled", True))
    article_marker = general.get("article_marker_name", DEFAULT_MARKER_NAME)
    directory_config = general.get("directory_config_filename", ".publish.json")
    directory_config_hide = _normalize_bool(general.get("directory_config_file_hide", True))
    language = general.get("language", "zh-CN")
    auto_start = _normalize_bool(general.get("launch_on_startup", False))

    # Editor settings
    auto_save_draft_enabled = _normalize_bool(editor.get("auto_save_enabled", True))
    auto_save_draft_interval = editor.get("auto_save_interval_minutes", 5)

    # Appearance settings
    theme_mode = appearance.get("theme_mode", "dark")
    accent_color = appearance.get("accent_color", "#3B82F6")
    animation_enabled = _normalize_bool(appearance.get("animation_enabled", True))
    interface_scale_percent = appearance.get("interface_scale_percent", 100)

    # Advanced settings
    developer_mode = _normalize_bool(advanced.get("developer_mode", {}).get("enabled", False))
    log_level = advanced.get("developer_mode", {}).get("log_level", "INFO")
    driver_path = advanced.get("developer_mode", {}).get("driver_path", "")
    headless_mode = _normalize_bool(advanced.get("developer_mode", {}).get("headless_enabled", False))
    performance_monitor = _normalize_bool(advanced.get("performance_monitor", {}).get("enabled", False))
    proxy_enabled = _normalize_bool(advanced.get("network_proxy", {}).get("enabled", False))
    proxy_protocol = advanced.get("network_proxy", {}).get("protocol", "http")
    proxy_host = advanced.get("network_proxy", {}).get("host", "")
    proxy_port = advanced.get("network_proxy", {}).get("port", 0)

    # Security settings
    access_password_enabled = _normalize_bool(security.get("access_password", {}).get("enabled", False))
    auto_lock_enabled = _normalize_bool(security.get("auto_lock", {}).get("enabled", True))
    auto_lock_timeout = security.get("auto_lock", {}).get("timeout_minutes", 30)

    # Notifications
    desktop_notifications = _normalize_bool(notifications.get("desktop", {}).get("enabled", True))
    smtp_enabled = _normalize_bool(notifications.get("email", {}).get("enabled", False))
    smtp_address = notifications.get("email", {}).get("address", "")
    webhook_url = ""  # Webhook URL not currently stored in config
    quiet_hours_enabled = _normalize_bool(notifications.get("quiet_hours", {}).get("enabled", False))
    quiet_hours_start = notifications.get("quiet_hours", {}).get("start", "22:00")
    quiet_hours_end = notifications.get("quiet_hours", {}).get("end", "08:00")

    # Storage - for frontend compatibility, provide placeholder templates for default values
    _system_runtime_db_path = storage.get("system_runtime_db_path", "")
    _secrets_path = storage.get("secrets_path", "")

    # Use placeholder templates if the value is empty or is the default relative path
    if not _system_runtime_db_path or _system_runtime_db_path in {
        "./res/db/system_runtime.db",
        "./res/runtime/system_runtime.db",
    }:
        runtime_data_path = "{系统根路径}/res/db/system_runtime.db"
    else:
        runtime_data_path = _system_runtime_db_path

    if not _secrets_path or _secrets_path == "./res/db/privacy.db":
        privacy_data_path = "{系统根路径}/res/db/privacy.db"
    else:
        privacy_data_path = _secrets_path

    view = {
        "app": deep_merge_dicts(app_data.get("app") if isinstance(app_data.get("app"), Mapping) else None),
        "storage": storage,
        "security": security,
        "general": general,
        "editor": editor,
        "appearance": appearance,
        "notifications": notifications,
        "advanced": advanced,
        "policies": {
            "queue": deep_merge_dicts(policies_data.get("queue") if isinstance(policies_data.get("queue"), Mapping) else None),
            "publish": deep_merge_dicts(policies_data.get("publish") if isinstance(policies_data.get("publish"), Mapping) else None),
            "messages": deep_merge_dicts(policies_data.get("messages") if isinstance(policies_data.get("messages"), Mapping) else None),
            "analytics": deep_merge_dicts(policies_data.get("analytics") if isinstance(policies_data.get("analytics"), Mapping) else None),
            "notifications": deep_merge_dicts(policy_notifications),
            "retention": deep_merge_dicts(policies_data.get("retention") if isinstance(policies_data.get("retention"), Mapping) else None),
        },
        # Flattened keys for frontend compatibility
        "marker_name": marker_name,
        "article_marker_enabled": article_marker_enabled,
        "article_marker": article_marker,
        "directory_config": directory_config,
        "directory_config_hide": directory_config_hide,
        "language": language,
        "auto_start": auto_start,
        "browser_path": default_browser_path,
        "auto_save_draft_enabled": auto_save_draft_enabled,
        "auto_save_draft_interval": auto_save_draft_interval,
        "theme_mode": theme_mode,
        "accent_color": accent_color,
        "animation_enabled": animation_enabled,
        "interface_scale_percent": interface_scale_percent,
        "developer_mode": developer_mode,
        "log_level": log_level,
        "driver_path": driver_path,
        "headless_mode": headless_mode,
        "performance_monitor": performance_monitor,
        "proxy_enabled": proxy_enabled,
        "proxy_protocol": proxy_protocol,
        "proxy_host": proxy_host,
        "proxy_port": proxy_port,
        "access_password_enabled": access_password_enabled,
        "auto_lock_enabled": auto_lock_enabled,
        "auto_lock_timeout": auto_lock_timeout,
        "desktop_notifications": desktop_notifications,
        "smtp_enabled": smtp_enabled,
        "smtp_address": smtp_address,
        "webhook_url": webhook_url,
        "quiet_hours_enabled": quiet_hours_enabled,
        "quiet_hours_start": quiet_hours_start,
        "quiet_hours_end": quiet_hours_end,
        "runtime_data_path": runtime_data_path,
        "privacy_data_path": privacy_data_path,
        "audit_log_days": audit_log_days,
        "audit_log_max_size_mb": audit_log_max_size_mb,
        "vault_path": vault_path,
        "attachment_path": attachment_path,
        "runtime_path": runtime_path,
        "plugin_scan_path": plugin_scan_path,
        "platform_draft_vault_path": platform_draft_vault_path,
        "default_browser_path": default_browser_path,
    }
    return view


def split_global_config_payload(
    payload: Mapping[str, Any],
    *,
    root_path: Path | None = None,
) -> dict[str, dict[str, Any]]:
    root = get_project_root(root_path)
    current_app = load_config_payload("app.json", root_path=root)
    current_settings = load_config_payload("settings.json", root_path=root)
    current_policies = load_config_payload("policies.json", root_path=root)
    defaults_app = get_default_config_payload("app.json")
    defaults_settings = get_default_config_payload("settings.json")
    defaults_policies = get_default_config_payload("policies.json")

    app_payload = deep_merge_dicts(defaults_app, current_app)
    settings_payload = deep_merge_dicts(defaults_settings, current_settings)
    policies_payload = deep_merge_dicts(defaults_policies, current_policies)
    incoming = deepcopy(dict(payload or {}))

    app_section = incoming.get("app") if isinstance(incoming.get("app"), Mapping) else None
    storage_section = incoming.get("storage") if isinstance(incoming.get("storage"), Mapping) else None
    security_section = incoming.get("security") if isinstance(incoming.get("security"), Mapping) else None
    general_section = incoming.get("general") if isinstance(incoming.get("general"), Mapping) else None
    editor_section = incoming.get("editor") if isinstance(incoming.get("editor"), Mapping) else None
    appearance_section = incoming.get("appearance") if isinstance(incoming.get("appearance"), Mapping) else None
    notifications_section = incoming.get("notifications") if isinstance(incoming.get("notifications"), Mapping) else None
    advanced_section = incoming.get("advanced") if isinstance(incoming.get("advanced"), Mapping) else None
    policies_section = incoming.get("policies") if isinstance(incoming.get("policies"), Mapping) else None

    app_payload["app"] = deep_merge_dicts(app_payload.get("app"), app_section)

    app_storage_section = None
    settings_storage_section = None
    if isinstance(storage_section, Mapping):
        app_storage_section = {
            key: value
            for key, value in storage_section.items()
            if key in {
                "config_root",
                "template_config_root",
                "privacy_db_path",
                "system_runtime_db_path",
                "platform_draft_vault_path",
                "resource_runtime_dirname",
                "runtime_db_filename",
                "plugin_scan_path",
                "default_browser_path",
                "vault_path",
                "attachment_path",
            }
        }
        settings_storage_section = {
            key: value
            for key, value in storage_section.items()
            if key in {"secrets_path"}
        }

    app_payload["storage"] = deep_merge_dicts(app_payload.get("storage"), app_storage_section)
    settings_payload["storage"] = deep_merge_dicts(settings_payload.get("storage"), settings_storage_section)

    app_security = deep_merge_dicts(app_payload.get("security"))
    settings_security = deep_merge_dicts(settings_payload.get("security"))
    if isinstance(security_section, Mapping):
        app_security = deep_merge_dicts(
            app_security,
            {key: value for key, value in security_section.items() if key not in {"access_password", "auto_lock"}},
        )
        settings_security = deep_merge_dicts(
            settings_security,
            {key: value for key, value in security_section.items() if key in {"access_password", "auto_lock"}},
        )
    app_payload["security"] = app_security
    settings_payload["security"] = settings_security

    settings_payload["general"] = deep_merge_dicts(settings_payload.get("general"), general_section)
    settings_payload["editor"] = deep_merge_dicts(settings_payload.get("editor"), editor_section)
    settings_payload["appearance"] = deep_merge_dicts(settings_payload.get("appearance"), appearance_section)
    settings_payload["advanced"] = deep_merge_dicts(settings_payload.get("advanced"), advanced_section)

    # Handle flat keys from frontend that map to nested config sections
    # Flat keys take precedence over nested sections when both are present
    # General section mappings
    general_flat_mappings = {
        "article_marker": "article_marker_name",
        "article_marker_enabled": "article_marker_enabled",
        "directory_config": "directory_config_filename",
        "directory_config_hide": "directory_config_file_hide",
        "language": "language",
        "auto_start": "launch_on_startup",
        # Frontend compatibility (camelCase settingId -> snake_case config key)
        "autoStart": "launch_on_startup",
    }
    for flat_key, nested_key in general_flat_mappings.items():
        if flat_key in incoming:
            if "general" not in settings_payload:
                settings_payload["general"] = {}
            settings_payload["general"][nested_key] = incoming[flat_key]

    # Editor section mappings
    if editor_section is None:
        if "auto_save_draft_enabled" in incoming:
            if "editor" not in settings_payload:
                settings_payload["editor"] = {}
            settings_payload["editor"]["auto_save_enabled"] = incoming["auto_save_draft_enabled"]
        if "auto_save_draft_interval" in incoming:
            if "editor" not in settings_payload:
                settings_payload["editor"] = {}
            settings_payload["editor"]["auto_save_interval_minutes"] = incoming["auto_save_draft_interval"]

    # Appearance section mappings
    # Flat keys override nested section values when both are present
    appearance_flat_mappings = {
        "theme_mode": "theme_mode",
        "accent_color": "accent_color",
        "animation_enabled": "animation_enabled",
    }
    for flat_key, nested_key in appearance_flat_mappings.items():
        if flat_key in incoming:
            if "appearance" not in settings_payload:
                settings_payload["appearance"] = {}
            # Flat key always overrides nested value
            settings_payload["appearance"][nested_key] = incoming[flat_key]

    # Advanced section mappings
    if advanced_section is None:
        if "performance_monitor" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "performance_monitor" not in settings_payload["advanced"]:
                settings_payload["advanced"]["performance_monitor"] = {}
            settings_payload["advanced"]["performance_monitor"]["enabled"] = incoming["performance_monitor"]
        if "developer_mode" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "developer_mode" not in settings_payload["advanced"]:
                settings_payload["advanced"]["developer_mode"] = {}
            settings_payload["advanced"]["developer_mode"]["enabled"] = incoming["developer_mode"]
        if "verbose_logging" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "developer_mode" not in settings_payload["advanced"]:
                settings_payload["advanced"]["developer_mode"] = {}
            settings_payload["advanced"]["developer_mode"]["log_level"] = "DEBUG" if incoming["verbose_logging"] else "INFO"

        # Proxy settings (advanced.network_proxy)
        if "proxy_enabled" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "network_proxy" not in settings_payload["advanced"]:
                settings_payload["advanced"]["network_proxy"] = {}
            settings_payload["advanced"]["network_proxy"]["enabled"] = incoming["proxy_enabled"]
        if "proxy_protocol" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "network_proxy" not in settings_payload["advanced"]:
                settings_payload["advanced"]["network_proxy"] = {}
            settings_payload["advanced"]["network_proxy"]["protocol"] = incoming["proxy_protocol"]
        if "proxy_host" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "network_proxy" not in settings_payload["advanced"]:
                settings_payload["advanced"]["network_proxy"] = {}
            settings_payload["advanced"]["network_proxy"]["host"] = incoming["proxy_host"]
        if "proxy_port" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "network_proxy" not in settings_payload["advanced"]:
                settings_payload["advanced"]["network_proxy"] = {}
            settings_payload["advanced"]["network_proxy"]["port"] = incoming["proxy_port"]

        # Selenium driver path (advanced.developer_mode.driver_path)
        # Support both selenium_driver_path (legacy), driver_path (snake_case), and defaultBrowserPath (camelCase)
        driver_path_value = incoming.get("driver_path") or incoming.get("selenium_driver_path") or incoming.get("defaultBrowserPath")
        if driver_path_value is not None:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "developer_mode" not in settings_payload["advanced"]:
                settings_payload["advanced"]["developer_mode"] = {}
            settings_payload["advanced"]["developer_mode"]["driver_path"] = driver_path_value
        if "headless_enabled" in incoming:
            if "advanced" not in settings_payload:
                settings_payload["advanced"] = {}
            if "developer_mode" not in settings_payload["advanced"]:
                settings_payload["advanced"]["developer_mode"] = {}
            settings_payload["advanced"]["developer_mode"]["headless_enabled"] = incoming["headless_enabled"]

    # Notifications mappings (desktop.enabled, email.enabled/address/scenes, webhook.enabled)
    if notifications_section is None:
        if "desktop_notification_enabled" in incoming:
            if "notifications" not in settings_payload:
                settings_payload["notifications"] = {}
            if "desktop" not in settings_payload["notifications"]:
                settings_payload["notifications"]["desktop"] = {}
            settings_payload["notifications"]["desktop"]["enabled"] = incoming["desktop_notification_enabled"]
        if "smtp_enabled" in incoming:
            if "notifications" not in settings_payload:
                settings_payload["notifications"] = {}
            if "email" not in settings_payload["notifications"]:
                settings_payload["notifications"]["email"] = {}
            settings_payload["notifications"]["email"]["enabled"] = incoming["smtp_enabled"]
        if "smtp_address" in incoming:
            if "notifications" not in settings_payload:
                settings_payload["notifications"] = {}
            if "email" not in settings_payload["notifications"]:
                settings_payload["notifications"]["email"] = {}
            settings_payload["notifications"]["email"]["address"] = incoming["smtp_address"]
        if "webhook_url" in incoming:
            if "notifications" not in settings_payload:
                settings_payload["notifications"] = {}
            if "webhook" not in settings_payload["notifications"]:
                settings_payload["notifications"]["webhook"] = {}
            settings_payload["notifications"]["webhook"]["enabled"] = bool(incoming["webhook_url"])

        # Quiet hours (notifications.quiet_hours.enabled)
        if "quiet_hours_enabled" in incoming:
            if "notifications" not in settings_payload:
                settings_payload["notifications"] = {}
            if "quiet_hours" not in settings_payload["notifications"]:
                settings_payload["notifications"]["quiet_hours"] = {}
            settings_payload["notifications"]["quiet_hours"]["enabled"] = incoming["quiet_hours_enabled"]

    # Security mappings
    if security_section is None:
        if "access_password_enabled" in incoming:
            if "security" not in settings_payload:
                settings_payload["security"] = {}
            if "access_password" not in settings_payload["security"]:
                settings_payload["security"]["access_password"] = {}
            settings_payload["security"]["access_password"]["enabled"] = incoming["access_password_enabled"]
        if "auto_lock_enabled" in incoming:
            if "security" not in settings_payload:
                settings_payload["security"] = {}
            if "auto_lock" not in settings_payload["security"]:
                settings_payload["security"]["auto_lock"] = {}
            settings_payload["security"]["auto_lock"]["enabled"] = incoming["auto_lock_enabled"]
        if "auto_lock_timeout" in incoming:
            if "security" not in settings_payload:
                settings_payload["security"] = {}
            if "auto_lock" not in settings_payload["security"]:
                settings_payload["security"]["auto_lock"] = {}
            settings_payload["security"]["auto_lock"]["timeout_minutes"] = incoming["auto_lock_timeout"]

    # Storage mappings (secrets_path, runtime_data_path)
    if storage_section is None:
        if "privacy_data_path" in incoming:
            if "storage" not in settings_payload:
                settings_payload["storage"] = {}
            settings_payload["storage"]["secrets_path"] = incoming["privacy_data_path"]
        if "runtime_data_path" in incoming:
            if "storage" not in settings_payload:
                settings_payload["storage"] = {}
            if "app" not in app_payload:
                app_payload["app"] = {}
            if "storage" not in app_payload["app"]:
                app_payload["app"]["storage"] = {}
            app_payload["app"]["storage"]["system_runtime_db_path"] = incoming["runtime_data_path"]

    if "marker_name" in incoming:
        settings_payload["general"]["article_marker_name"] = str(incoming.get("marker_name") or DEFAULT_MARKER_NAME).strip() or DEFAULT_MARKER_NAME
    if "default_browser_path" in incoming:
        app_payload["storage"]["default_browser_path"] = incoming.get("default_browser_path", "")
    if "plugin_scan_path" in incoming:
        app_payload["storage"]["plugin_scan_path"] = incoming.get("plugin_scan_path", "")
    if "platform_draft_vault_path" in incoming:
        app_payload["storage"]["platform_draft_vault_path"] = incoming.get("platform_draft_vault_path", "")
    if "vault_path" in incoming:
        app_payload["storage"]["vault_path"] = incoming.get("vault_path", "")
    if "attachment_path" in incoming:
        app_payload["storage"]["attachment_path"] = incoming.get("attachment_path", "")

    settings_notifications = deep_merge_dicts(settings_payload.get("notifications"))
    policies_notifications = deep_merge_dicts(policies_payload.get("notifications"))
    if isinstance(notifications_section, Mapping):
        if "desktop" in notifications_section:
            settings_notifications["desktop"] = deep_merge_dicts(settings_notifications.get("desktop"), notifications_section.get("desktop"))
            policies_notifications["desktop_enabled"] = _normalize_bool(settings_notifications.get("desktop", {}).get("enabled"))
        if "email" in notifications_section:
            settings_notifications["email"] = deep_merge_dicts(settings_notifications.get("email"), notifications_section.get("email"))
            policies_notifications["email_enabled"] = _normalize_bool(settings_notifications.get("email", {}).get("enabled"))
        if "webhook" in notifications_section:
            settings_notifications["webhook"] = deep_merge_dicts(settings_notifications.get("webhook"), notifications_section.get("webhook"))
            policies_notifications["webhook_enabled"] = _normalize_bool(settings_notifications.get("webhook", {}).get("enabled"))
        if "quiet_hours" in notifications_section:
            policies_notifications["quiet_hours"] = deep_merge_dicts(
                policies_notifications.get("quiet_hours"),
                notifications_section.get("quiet_hours"),
            )
    settings_payload["notifications"] = settings_notifications
    policies_payload["notifications"] = policies_notifications

    policies_payload["queue"] = deep_merge_dicts(
        policies_payload.get("queue"),
        policies_section.get("queue") if isinstance(policies_section, Mapping) and isinstance(policies_section.get("queue"), Mapping) else None,
        incoming.get("queue") if isinstance(incoming.get("queue"), Mapping) else None,
    )
    policies_payload["publish"] = deep_merge_dicts(
        policies_payload.get("publish"),
        policies_section.get("publish") if isinstance(policies_section, Mapping) and isinstance(policies_section.get("publish"), Mapping) else None,
        incoming.get("publish") if isinstance(incoming.get("publish"), Mapping) else None,
    )
    policies_payload["messages"] = deep_merge_dicts(
        policies_payload.get("messages"),
        policies_section.get("messages") if isinstance(policies_section, Mapping) and isinstance(policies_section.get("messages"), Mapping) else None,
        incoming.get("messages") if isinstance(incoming.get("messages"), Mapping) else None,
    )
    policies_payload["analytics"] = deep_merge_dicts(
        policies_payload.get("analytics"),
        policies_section.get("analytics") if isinstance(policies_section, Mapping) and isinstance(policies_section.get("analytics"), Mapping) else None,
        incoming.get("analytics") if isinstance(incoming.get("analytics"), Mapping) else None,
    )
    policies_payload["retention"] = deep_merge_dicts(
        policies_payload.get("retention"),
        policies_section.get("retention") if isinstance(policies_section, Mapping) and isinstance(policies_section.get("retention"), Mapping) else None,
        incoming.get("retention") if isinstance(incoming.get("retention"), Mapping) else None,
    )

    # Handle flat retention keys (map to nested retention section)
    retention_flat_mappings = {
        "audit_log_days": "audit_log_days",
        "audit_log_max_size_mb": "audit_log_max_size_mb",
    }
    for flat_key, nested_key in retention_flat_mappings.items():
        if flat_key in incoming:
            if "retention" not in policies_payload:
                policies_payload["retention"] = {}
            policies_payload["retention"][nested_key] = incoming[flat_key]

    return {
        "app.json": deep_merge_dicts(defaults_app, app_payload),
        "settings.json": deep_merge_dicts(defaults_settings, settings_payload),
        "policies.json": deep_merge_dicts(defaults_policies, policies_payload),
    }


def migrate_legacy_platform_config(
    root_path: Path | None = None,
    *,
    legacy_store_path: Path | None = None,
) -> bool:
    root = get_project_root(root_path)
    legacy_path = Path(legacy_store_path) if legacy_store_path is not None else get_default_config_store_path(root)
    if not legacy_path.exists():
        return False

    legacy_payload = _read_json_file(legacy_path)
    if not legacy_payload:
        return False

    legacy_global = dict(legacy_payload.get("global_config") or {})
    legacy_plugin_configs = dict(legacy_payload.get("plugin_configs") or {})

    app_payload = load_config_payload("app.json", root_path=root)
    settings_payload = load_config_payload("settings.json", root_path=root)
    plugins_payload = load_config_payload("plugins.json", root_path=root)

    # Ensure storage section exists in app_payload
    if "storage" not in app_payload:
        app_payload["storage"] = {}

    app_payload["storage"]["default_browser_path"] = legacy_global.get(
        "default_browser_path",
        app_payload["storage"].get("default_browser_path", ""),
    )
    app_payload["storage"]["plugin_scan_path"] = legacy_global.get(
        "plugin_scan_path",
        app_payload["storage"].get("plugin_scan_path", ""),
    )
    app_payload["storage"]["vault_path"] = legacy_global.get(
        "vault_path",
        app_payload["storage"].get("vault_path", ""),
    )
    app_payload["storage"]["attachment_path"] = legacy_global.get(
        "attachment_path",
        app_payload["storage"].get("attachment_path", ""),
    )

    if legacy_global.get("marker_name"):
        settings_payload["general"]["article_marker_enabled"] = True
        settings_payload["general"]["article_marker_name"] = str(legacy_global["marker_name"]).strip() or DEFAULT_MARKER_NAME

    plugins_section = dict(plugins_payload.get("plugins") or {})
    for plugin_id, config in legacy_plugin_configs.items():
        normalized_plugin_id = str(plugin_id or "").strip()
        if not normalized_plugin_id:
            continue
        entry = dict(plugins_section.get(normalized_plugin_id) or {})
        entry["enabled"] = bool(entry.get("enabled", True))
        entry["settings"] = deep_merge_dicts(entry.get("settings"), config if isinstance(config, Mapping) else None)
        plugins_section[normalized_plugin_id] = entry
    plugins_payload["plugins"] = plugins_section

    save_config_payload("app.json", app_payload, root_path=root)
    save_config_payload("settings.json", settings_payload, root_path=root)
    save_config_payload("plugins.json", plugins_payload, root_path=root)
    return True
