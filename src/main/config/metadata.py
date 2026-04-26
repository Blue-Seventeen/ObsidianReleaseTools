"""Read-only metadata for system settings configuration.

This module provides:
- Field metadata (description, type, constraints, readonly status)
- UI configuration (sections, navigation, header)
- Configuration schema descriptions
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class FieldMetadata:
    """Metadata for a configuration field."""

    path: str
    type: str
    required: bool
    default: Any
    description: str
    readonly: bool = False
    init_only: bool = False
    sensitive: bool = False
    min_value: int | float | None = None
    max_value: int | float | None = None
    allowed_values: list[Any] | None = None
    pattern: str | None = None


@dataclass(frozen=True)
class SectionMetadata:
    """Metadata for a settings section."""

    id: str
    title: str
    icon: str
    icon_tone: str
    description: str = ""
    order: int = 0


@dataclass(frozen=True)
class FileMetadata:
    """Metadata for a configuration file."""

    file_name: str
    description: str
    schema_version: int
    mutable: bool = True


# Field metadata definitions
_FIELD_METADATA: dict[str, FieldMetadata] = {
    # General settings
    "general.language": FieldMetadata(
        path="general.language",
        type="string",
        required=True,
        default="zh-CN",
        description="System interface language",
        readonly=False,
        allowed_values=["zh-CN", "zh-TW", "en-US", "ja-JP"],
    ),
    "general.article_marker_enabled": FieldMetadata(
        path="general.article_marker_enabled",
        type="boolean",
        required=True,
        default=True,
        description="Enable article embedded marker for change detection",
        readonly=False,
    ),
    "general.article_marker_name": FieldMetadata(
        path="general.article_marker_name",
        type="string",
        required=True,
        default="Hack3rxReleaseTools",
        description="Article embedded marker name",
        readonly=False,
        pattern=r"^[a-zA-Z0-9_\-\.]+$",
    ),
    "general.directory_config_filename": FieldMetadata(
        path="general.directory_config_filename",
        type="string",
        required=True,
        default=".publish.json",
        description="Directory-level configuration file name",
        readonly=False,
    ),
    "general.launch_on_startup": FieldMetadata(
        path="general.launch_on_startup",
        type="boolean",
        required=True,
        default=False,
        description="Auto-launch on system startup",
        readonly=False,
    ),
    # Storage paths
    "storage.vault_path": FieldMetadata(
        path="vault_path",
        type="string",
        required=False,
        default="",
        description="Path to the Obsidian vault",
        readonly=False,
    ),
    "storage.attachment_path": FieldMetadata(
        path="attachment_path",
        type="string",
        required=False,
        default="",
        description="Path for attachment storage",
        readonly=False,
    ),
    "storage.runtime_path": FieldMetadata(
        path="runtime_path",
        type="string",
        required=True,
        default="./res/state",
        description="Non-database runtime state path (locks/snapshots/backups); legacy UI alias",
        readonly=False,
        init_only=True,
    ),
    "storage.plugin_scan_path": FieldMetadata(
        path="plugin_scan_path",
        type="string",
        required=True,
        default="",
        description="Plugin scanning directory",
        readonly=False,
    ),
    "storage.default_browser_path": FieldMetadata(
        path="default_browser_path",
        type="string",
        required=False,
        default="",
        description="Default browser for automated publishing",
        readonly=False,
    ),
    "storage.secrets_path": FieldMetadata(
        path="storage.secrets_path",
        type="string",
        required=True,
        default="./res/db/privacy.db",
        description="Path to privacy database for sensitive data",
        readonly=True,
        init_only=True,
    ),
    "storage.platform_draft_vault_path": FieldMetadata(
        path="storage.platform_draft_vault_path",
        type="string",
        required=True,
        default="./res/vaults/platform_drafts",
        description="Path to the built-in platform draft vault",
        readonly=True,
        init_only=True,
    ),
    # Security
    "security.access_password_enabled": FieldMetadata(
        path="security.access_password.enabled",
        type="boolean",
        required=True,
        default=False,
        description="Require password on startup",
        readonly=False,
    ),
    "security.auto_lock_enabled": FieldMetadata(
        path="security.auto_lock.enabled",
        type="boolean",
        required=True,
        default=True,
        description="Enable auto-lock on idle",
        readonly=False,
    ),
    "security.auto_lock_timeout_minutes": FieldMetadata(
        path="security.auto_lock.timeout_minutes",
        type="integer",
        required=True,
        default=30,
        description="Auto-lock timeout in minutes",
        readonly=False,
        min_value=1,
        max_value=120,
    ),
    # Editor
    "editor.auto_save_enabled": FieldMetadata(
        path="editor.auto_save_enabled",
        type="boolean",
        required=True,
        default=True,
        description="Enable auto-save while editing",
        readonly=False,
    ),
    "editor.auto_save_interval_minutes": FieldMetadata(
        path="editor.auto_save_interval_minutes",
        type="integer",
        required=True,
        default=5,
        description="Auto-save interval in minutes",
        readonly=False,
        min_value=1,
        max_value=60,
    ),
    # Appearance
    "appearance.theme_mode": FieldMetadata(
        path="appearance.theme_mode",
        type="string",
        required=True,
        default="dark",
        description="Theme mode",
        readonly=False,
        allowed_values=["dark", "light", "system"],
    ),
    "appearance.accent_color": FieldMetadata(
        path="appearance.accent_color",
        type="string",
        required=True,
        default="#3B82F6",
        description="Accent color",
        readonly=False,
        pattern=r"^#[0-9A-Fa-f]{6}$",
    ),
    "appearance.interface_scale_percent": FieldMetadata(
        path="appearance.interface_scale_percent",
        type="integer",
        required=True,
        default=100,
        description="Interface scaling percentage",
        readonly=False,
        min_value=80,
        max_value=150,
    ),
    "appearance.animation_enabled": FieldMetadata(
        path="appearance.animation_enabled",
        type="boolean",
        required=True,
        default=True,
        description="Enable interface animations",
        readonly=False,
    ),
    # Notifications - Desktop
    "notifications.desktop_enabled": FieldMetadata(
        path="notifications.desktop.enabled",
        type="boolean",
        required=True,
        default=True,
        description="Enable desktop notifications",
        readonly=False,
    ),
    # Notifications - Email
    "notifications.email_enabled": FieldMetadata(
        path="notifications.email.enabled",
        type="boolean",
        required=True,
        default=False,
        description="Enable email notifications",
        readonly=False,
    ),
    "notifications.email_address": FieldMetadata(
        path="notifications.email.address",
        type="string",
        required=False,
        default="",
        description="Email address for notifications",
        readonly=False,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
    "notifications.email_scenes": FieldMetadata(
        path="notifications.email.scenes",
        type="array",
        required=True,
        default=["daily_summary", "publish_failed", "quota_warning"],
        description="Email notification scenarios",
        readonly=False,
    ),
    # Notifications - Webhook
    "notifications.webhook_enabled": FieldMetadata(
        path="notifications.webhook.enabled",
        type="boolean",
        required=True,
        default=False,
        description="Enable webhook notifications",
        readonly=False,
    ),
    # Advanced - Developer mode
    "advanced.developer_mode_enabled": FieldMetadata(
        path="advanced.developer_mode.enabled",
        type="boolean",
        required=True,
        default=False,
        description="Enable developer mode",
        readonly=False,
    ),
    "advanced.developer_mode_log_level": FieldMetadata(
        path="advanced.developer_mode.log_level",
        type="string",
        required=True,
        default="INFO",
        description="Logging level",
        readonly=False,
        allowed_values=["ERROR", "WARNING", "INFO", "DEBUG", "VERBOSE"],
    ),
    "advanced.developer_mode_driver_path": FieldMetadata(
        path="advanced.developer_mode.driver_path",
        type="string",
        required=False,
        default="",
        description="Selenium driver path",
        readonly=False,
    ),
    "advanced.developer_mode_headless_enabled": FieldMetadata(
        path="advanced.developer_mode.headless_enabled",
        type="boolean",
        required=True,
        default=False,
        description="Enable headless browser mode",
        readonly=False,
    ),
    # Advanced - Network proxy
    "advanced.network_proxy_enabled": FieldMetadata(
        path="advanced.network_proxy.enabled",
        type="boolean",
        required=True,
        default=False,
        description="Enable network proxy",
        readonly=False,
    ),
    "advanced.network_proxy_protocol": FieldMetadata(
        path="advanced.network_proxy.protocol",
        type="string",
        required=True,
        default="http",
        description="Proxy protocol",
        readonly=False,
        allowed_values=["http", "https", "socks5"],
    ),
    "advanced.network_proxy_host": FieldMetadata(
        path="advanced.network_proxy.host",
        type="string",
        required=False,
        default="",
        description="Proxy host",
        readonly=False,
    ),
    "advanced.network_proxy_port": FieldMetadata(
        path="advanced.network_proxy.port",
        type="integer",
        required=False,
        default=0,
        description="Proxy port",
        readonly=False,
        min_value=1,
        max_value=65535,
    ),
    # Advanced - Performance monitor
    "advanced.performance_monitor_enabled": FieldMetadata(
        path="advanced.performance_monitor.enabled",
        type="boolean",
        required=True,
        default=True,
        description="Enable performance monitoring",
        readonly=False,
    ),
}


# Section metadata definitions
_SECTION_METADATA: dict[str, SectionMetadata] = {
    "general": SectionMetadata(
        id="general",
        title="通用设置",
        icon="settings",
        icon_tone="purple",
        description="管理全局配置与系统行为",
        order=10,
    ),
    "appearance": SectionMetadata(
        id="appearance",
        title="外观主题",
        icon="palette",
        icon_tone="cyan",
        description="自定义界面外观",
        order=20,
    ),
    "notifications": SectionMetadata(
        id="notifications",
        title="通知管理",
        icon="bell",
        icon_tone="yellow",
        description="配置通知方式与免打扰时段",
        order=30,
    ),
    "security": SectionMetadata(
        id="security",
        title="安全隐私",
        icon="shield",
        icon_tone="green",
        description="访问密码、数据加密与自动锁定",
        order=40,
    ),
    "advanced": SectionMetadata(
        id="advanced",
        title="高级选项",
        icon="settings",
        icon_tone="orange",
        description="开发者模式、网络代理与备份恢复",
        order=50,
    ),
    "about": SectionMetadata(
        id="about",
        title="关于系统",
        icon="info",
        icon_tone="gray",
        description="版本信息与运行环境",
        order=60,
    ),
}


# File metadata definitions
_FILE_METADATA: dict[str, FileMetadata] = {
    "app.json": FileMetadata(
        file_name="app.json",
        description="Application base configuration",
        schema_version=1,
        mutable=True,
    ),
    "settings.json": FileMetadata(
        file_name="settings.json",
        description="System settings current values",
        schema_version=1,
        mutable=True,
    ),
    "policies.json": FileMetadata(
        file_name="policies.json",
        description="System policies and constraints",
        schema_version=1,
        mutable=True,
    ),
    "plugins.json": FileMetadata(
        file_name="plugins.json",
        description="Plugin market and plugin settings",
        schema_version=1,
        mutable=True,
    ),
    "ui.json": FileMetadata(
        file_name="ui.json",
        description="UI metadata configuration",
        schema_version=1,
        mutable=False,
    ),
    "platforms.json": FileMetadata(
        file_name="platforms.json",
        description="Platform registration metadata",
        schema_version=1,
        mutable=False,
    ),
    "analytics.json": FileMetadata(
        file_name="analytics.json",
        description="Analytics default dimensions",
        schema_version=1,
        mutable=False,
    ),
    "resource_repository.json": FileMetadata(
        file_name="resource_repository.json",
        description="Resource repository display configuration",
        schema_version=1,
        mutable=True,
    ),
    "quota.json": FileMetadata(
        file_name="quota.json",
        description="Quota management static templates",
        schema_version=1,
        mutable=True,
    ),
}


# Navigation configuration
_NAVIGATION_CONFIG: list[dict[str, Any]] = [
    {"id": "general", "label": "通用设置", "icon": "settings"},
    {"id": "appearance", "label": "外观主题", "icon": "palette"},
    {"id": "notifications", "label": "通知管理", "icon": "bell"},
    {"id": "security", "label": "安全隐私", "icon": "shield"},
    {"id": "advanced", "label": "高级选项", "icon": "settings"},
    {"id": "about", "label": "关于系统", "icon": "info"},
]


def get_field_metadata(field_path: str) -> FieldMetadata | None:
    """Get metadata for a specific field by its dot-notation path."""
    return _FIELD_METADATA.get(field_path)


def list_field_metadata(section_id: str | None = None) -> list[FieldMetadata]:
    """List all field metadata, optionally filtered by section."""
    if section_id is None:
        return list(_FIELD_METADATA.values())

    prefix = f"{section_id}."
    return [
        meta for path, meta in _FIELD_METADATA.items()
        if path.startswith(prefix) or path.startswith(section_id)
    ]


def get_section_metadata(section_id: str) -> SectionMetadata | None:
    """Get metadata for a specific section."""
    return _SECTION_METADATA.get(section_id)


def list_section_metadata() -> list[SectionMetadata]:
    """List all section metadata sorted by order."""
    return sorted(_SECTION_METADATA.values(), key=lambda s: s.order)


def get_file_metadata(file_name: str) -> FileMetadata | None:
    """Get metadata for a specific configuration file."""
    return _FILE_METADATA.get(file_name)


def list_file_metadata() -> list[FileMetadata]:
    """List all file metadata."""
    return list(_FILE_METADATA.values())


def get_navigation_config() -> list[dict[str, Any]]:
    """Get navigation configuration for settings page."""
    return deepcopy(_NAVIGATION_CONFIG)


def get_readonly_fields() -> set[str]:
    """Get set of readonly field paths."""
    return {path for path, meta in _FIELD_METADATA.items() if meta.readonly}


def get_init_only_fields() -> set[str]:
    """Get set of init-only field paths (can only be set during initialization)."""
    return {path for path, meta in _FIELD_METADATA.items() if meta.init_only}


def get_sensitive_fields() -> set[str]:
    """Get set of sensitive field paths (should be masked in UI)."""
    return {path for path, meta in _FIELD_METADATA.items() if meta.sensitive}


def validate_field_value(field_path: str, value: Any) -> tuple[bool, str | None]:
    """Validate a field value against its metadata constraints.

    Returns:
        Tuple of (is_valid, error_message)
    """
    meta = get_field_metadata(field_path)
    if meta is None:
        return True, None  # Unknown field, skip validation

    # Type validation
    if meta.type == "boolean":
        if not isinstance(value, bool):
            return False, f"Field {field_path} must be a boolean"
    elif meta.type == "integer":
        if not isinstance(value, int):
            return False, f"Field {field_path} must be an integer"
    elif meta.type == "number":
        if not isinstance(value, (int, float)):
            return False, f"Field {field_path} must be a number"
    elif meta.type == "string":
        if not isinstance(value, str):
            return False, f"Field {field_path} must be a string"
    elif meta.type == "array":
        if not isinstance(value, list):
            return False, f"Field {field_path} must be an array"

    # Range validation
    if isinstance(value, (int, float)):
        if meta.min_value is not None and value < meta.min_value:
            return False, f"Field {field_path} must be >= {meta.min_value}"
        if meta.max_value is not None and value > meta.max_value:
            return False, f"Field {field_path} must be <= {meta.max_value}"

    # Allowed values validation
    if meta.allowed_values is not None and value not in meta.allowed_values:
        return False, f"Field {field_path} must be one of {meta.allowed_values}"

    # Pattern validation
    if meta.pattern is not None and isinstance(value, str):
        import re
        if not re.match(meta.pattern, value):
            return False, f"Field {field_path} does not match pattern {meta.pattern}"

    return True, None


def build_ui_schema(*, root_path: Path | None = None) -> dict[str, Any]:
    """Build complete UI schema for system settings page.

    This includes:
    - Section definitions with fields
    - Navigation structure
    - Field metadata (readonly, init_only, sensitive, constraints)
    """
    sections: list[dict[str, Any]] = []

    for section_meta in list_section_metadata():
        fields = list_field_metadata(section_meta.id)

        section_def: dict[str, Any] = {
            "id": section_meta.id,
            "title": section_meta.title,
            "icon": section_meta.icon,
            "iconTone": section_meta.icon_tone,
            "description": section_meta.description,
            "fields": [
                {
                    "path": f.path,
                    "type": f.type,
                    "required": f.required,
                    "default": f.default,
                    "description": f.description,
                    "readonly": f.readonly,
                    "initOnly": f.init_only,
                    "sensitive": f.sensitive,
                    "minValue": f.min_value,
                    "maxValue": f.max_value,
                    "allowedValues": f.allowed_values,
                    "pattern": f.pattern,
                }
                for f in fields
            ],
        }
        sections.append(section_def)

    return {
        "navigation": get_navigation_config(),
        "sections": sections,
        "readonlyFields": list(get_readonly_fields()),
        "initOnlyFields": list(get_init_only_fields()),
        "sensitiveFields": list(get_sensitive_fields()),
    }


def build_field_index() -> dict[str, dict[str, Any]]:
    """Build a flat index of all fields for quick lookup.

    Returns:
        Dict mapping field_path to field metadata dict
    """
    index: dict[str, dict[str, Any]] = {}
    for meta in _FIELD_METADATA.values():
        index[meta.path] = {
            "type": meta.type,
            "required": meta.required,
            "default": meta.default,
            "description": meta.description,
            "readonly": meta.readonly,
            "initOnly": meta.init_only,
            "sensitive": meta.sensitive,
            "minValue": meta.min_value,
            "maxValue": meta.max_value,
            "allowedValues": meta.allowed_values,
            "pattern": meta.pattern,
        }
    return index
