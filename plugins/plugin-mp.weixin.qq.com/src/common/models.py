from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PluginMetadata:
    plugin_id: str
    platform: str
    version: str


@dataclass(frozen=True)
class AccountContext:
    account_id: str
    display_name: str = ""
    appid: str = ""
    appsecret: str = ""
    cookie: str = ""
    username: str = ""
    password: str = ""
    author: str = ""
    thumb_image: str = ""
    attachment_directory_path: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TaskInfo:
    task_id: str
    task_type: str
    status: str = "pending"
    progress: int = 0
    created_at: int = 0
    updated_at: int = 0


@dataclass(frozen=True)
class ChallengeInfo:
    challenge_id: str
    type: str
    message: str
    payload: dict[str, Any] = field(default_factory=dict)
