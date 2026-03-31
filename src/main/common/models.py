"""Shared dataclasses used across platform-side services."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


def serialize_value(value: Any) -> Any:
    """Convert common Python objects into plain JSON-safe values."""

    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return serialize_value(asdict(value))
    if isinstance(value, list):
        return [serialize_value(item) for item in value]
    if isinstance(value, tuple):
        return [serialize_value(item) for item in value]
    if isinstance(value, set):
        return [serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): serialize_value(item) for key, item in value.items()}
    return value


@dataclass
class SerializableModel:
    """Small helper base for contract-like dataclasses."""

    def to_dict(self) -> dict[str, Any]:
        return serialize_value(asdict(self))


@dataclass
class PluginRecord(SerializableModel):
    plugin_id: str
    platform: str
    version: str
    entry: str
    status: str
    capabilities: dict[str, Any] = field(default_factory=dict)


@dataclass
class AccountRecord(SerializableModel):
    account_id: str
    plugin_id: str
    display_name: str
    is_default: bool = False
    config: dict[str, Any] = field(default_factory=dict)
    credentials: dict[str, Any] = field(default_factory=dict)
    session_summary: dict[str, Any] = field(default_factory=dict)


@dataclass
class ArticleRecord(SerializableModel):
    id: int | None
    article_id: str
    current_path: str
    title: str
    content_md5: str
    status: str = "tracked"
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ArticlePathRecord(SerializableModel):
    article_id: str
    path: str
    is_current: bool = True
    is_deleted: bool = False


@dataclass
class PublishTaskRecord(SerializableModel):
    task_id: str
    plugin_id: str
    account_id: str
    article_id: str
    status: str
    challenge_type: str | None = None
    error_message: str | None = None


@dataclass
class MessageDisplay(SerializableModel):
    channel: str
    sticky: bool = False
    priority: str = "normal"


@dataclass
class MessageAction(SerializableModel):
    label: str
    callback_name: str
    callback_payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class PluginMessageRecord(SerializableModel):
    message_id: str
    plugin_id: str
    account_id: str | None
    task_id: str | None
    level: str
    category: str
    code: str
    title: str
    message: str
    detail: str | None = None
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"
    display: MessageDisplay | None = None
    action: MessageAction | None = None
