"""Shared enums for platform-side state management."""

from __future__ import annotations

from enum import Enum


class PluginStatus(str, Enum):
    DISCOVERED = "discovered"
    LOADED = "loaded"
    DISABLED = "disabled"
    FAILED = "failed"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    WAITING_CHALLENGE = "waiting_challenge"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MessageLevel(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class MessageCategory(str, Enum):
    LOG = "log"
    ERROR = "error"
    CHALLENGE = "challenge"
    PUBLISH = "publish"
    REVIEW = "review"
    QUOTA = "quota"


class MessageStatus(str, Enum):
    PENDING = "pending"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"
    EXPIRED = "expired"


class ActionType(str, Enum):
    OPEN_PAGE = "open_page"
    OPEN_MODAL = "open_modal"
    OPEN_DRAWER = "open_drawer"
    OPEN_EXTERNAL_URL = "open_external_url"
    CALL_API = "call_api"
