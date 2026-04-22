"""Contracts and data models used by the platform-side plugin manager."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Protocol, runtime_checkable

from src.main.common.models import PluginRecord, SerializableModel

PLUGIN_SOURCE_DIRECTORY = "directory"
PLUGIN_SOURCE_ZIP = "zip"

PLUGIN_SOURCE_PRIORITY = {
    PLUGIN_SOURCE_DIRECTORY: 0,
    PLUGIN_SOURCE_ZIP: 1,
}

REQUIRED_PLUGIN_METHODS = (
    "get_manifest",
    "get_capabilities",
    "get_config_schema",
    "get_account_schema",
    "get_style_templates",
    "validate_config",
    "validate_account_context",
    "activate_account",
    "get_active_account",
    "get_session_state",
    "login",
    "transform_content",
    "get_publish_schema",
    "validate_publish_payload",
    "create_draft",
    "publish",
    "upload_asset",
    "get_task",
    "resolve_challenge",
    "poll_messages",
    "ack_messages",
    "invoke_action_callback",
)


@runtime_checkable
class PluginEntryProtocol(Protocol):
    """Runtime protocol required by the platform side."""

    def get_manifest(self) -> dict[str, Any]: ...

    def get_capabilities(self) -> dict[str, Any]: ...

    def get_config_schema(self) -> dict[str, Any]: ...

    def get_account_schema(self) -> dict[str, Any]: ...

    def get_style_templates(self) -> dict[str, Any]: ...

    def validate_config(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def get_active_account(self) -> dict[str, Any]: ...

    def get_session_state(self) -> dict[str, Any]: ...

    def login(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def transform_content(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def get_publish_schema(self) -> dict[str, Any]: ...

    def validate_publish_payload(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def upload_asset(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def get_task(self, task_id: str) -> dict[str, Any]: ...

    def resolve_challenge(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def poll_messages(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def ack_messages(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def invoke_action_callback(self, payload: dict[str, Any]) -> dict[str, Any]: ...


def normalize_entry_path(entry: str) -> Path:
    """Normalize a manifest entry path into a safe relative ``Path``."""

    normalized = str(entry).strip().replace("\\", "/")
    pure_path = PurePosixPath(normalized)
    return Path(*pure_path.parts)


@dataclass
class PluginCandidate(SerializableModel):
    """A discovered filesystem candidate before manifest loading."""

    source_type: str
    source_path: Path

    @property
    def priority(self) -> int:
        return PLUGIN_SOURCE_PRIORITY.get(self.source_type, 99)


@dataclass
class PluginSource(SerializableModel):
    """A resolved plugin source with a concrete root and manifest path."""

    source_type: str
    source_path: Path
    root_path: Path
    manifest_path: Path
    readme_path: Path
    extracted_path: Path | None = None

    @property
    def priority(self) -> int:
        return PLUGIN_SOURCE_PRIORITY.get(self.source_type, 99)


@dataclass
class PluginManifest(SerializableModel):
    """Validated plugin manifest payload."""

    plugin_id: str
    name: str
    version: str
    platform: str
    entry: str
    capabilities: list[str] = field(default_factory=list)
    interface_version: str | None = None
    min_platform_version: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def entry_path(self) -> Path:
        return normalize_entry_path(self.entry)


@dataclass
class PluginValidationSnapshot(SerializableModel):
    """Validated runtime payloads returned by the plugin entry object."""

    runtime_manifest: dict[str, Any]
    capabilities: dict[str, Any]
    config_schema: dict[str, Any]
    account_schema: dict[str, Any]
    style_templates: dict[str, Any]
    publish_schema: dict[str, Any]


@dataclass
class PluginRegistration(SerializableModel):
    """Serializable metadata stored in the registry."""

    manifest: PluginManifest
    source: PluginSource
    record: PluginRecord
    manifest_capabilities: list[str] = field(default_factory=list)
    runtime_manifest: dict[str, Any] = field(default_factory=dict)
    capabilities: dict[str, Any] = field(default_factory=dict)
    config_schema: dict[str, Any] = field(default_factory=dict)
    account_schema: dict[str, Any] = field(default_factory=dict)
    style_templates: dict[str, Any] = field(default_factory=dict)
    publish_schema: dict[str, Any] = field(default_factory=dict)

    def to_summary(self) -> dict[str, Any]:
        payload = self.record.to_dict()
        payload.update(
            {
                "name": self.manifest.name,
                "source_type": self.source.source_type,
                "source_path": self.source.source_path,
                "root_path": self.source.root_path,
                "manifest_path": self.source.manifest_path,
                "readme_path": self.source.readme_path,
                "manifest_capabilities": list(self.manifest_capabilities),
            }
        )
        return payload

    def to_detail(self) -> dict[str, Any]:
        payload = self.to_summary()
        payload.update(
            {
                "manifest": self.manifest.to_dict(),
                "runtime_manifest": dict(self.runtime_manifest),
                "config_schema": dict(self.config_schema),
                "account_schema": dict(self.account_schema),
                "style_templates": dict(self.style_templates),
                "publish_schema": dict(self.publish_schema),
            }
        )
        return payload


@dataclass
class PluginLoadFailure(SerializableModel):
    """Structured plugin loading failure used for diagnostics."""

    source_type: str
    source_path: Path
    error_code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class LoadedPluginBundle:
    """Runtime bundle kept in memory by the registry."""

    registration: PluginRegistration
    plugin: PluginEntryProtocol
