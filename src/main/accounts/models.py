from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _copy_mapping(payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
    return deepcopy(dict(payload or {}))


@dataclass(frozen=True)
class AccountRecord:
    account_id: str
    plugin_id: str
    display_name: str = ""
    description: str = ""
    is_default: bool = False
    config: dict[str, Any] = field(default_factory=dict)
    credentials: dict[str, Any] = field(default_factory=dict)
    session_summary: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any]) -> "AccountRecord":
        created_at = str(payload.get("created_at") or utc_now_iso()).strip()
        updated_at = str(payload.get("updated_at") or created_at).strip()
        return cls(
            account_id=str(payload.get("account_id") or "").strip(),
            plugin_id=str(payload.get("plugin_id") or "").strip(),
            display_name=str(payload.get("display_name") or "").strip(),
            description=str(payload.get("description") or "").strip(),
            is_default=bool(payload.get("is_default", False)),
            config=_copy_mapping(payload.get("config")),
            credentials=_copy_mapping(payload.get("credentials")),
            session_summary=_copy_mapping(payload.get("session_summary")),
            created_at=created_at,
            updated_at=updated_at,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "account_id": self.account_id,
            "plugin_id": self.plugin_id,
            "display_name": self.display_name,
            "description": self.description,
            "is_default": self.is_default,
            "config": _copy_mapping(self.config),
            "credentials": _copy_mapping(self.credentials),
            "session_summary": _copy_mapping(self.session_summary),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def to_dict_for_json(self) -> dict[str, Any]:
        """Export for JSON file storage (without sensitive credentials).

        凭证只存储在加密数据库中，JSON 文件只保存元数据。
        session_summary 可以保留（包含非敏感的登录状态信息）。
        """
        # Remove sensitive fields from session_summary
        safe_session_summary = {}
        if self.session_summary:
            # Only keep non-sensitive fields
            safe_fields = {"login_method", "login_url", "status"}
            for key in safe_fields:
                if key in self.session_summary:
                    safe_session_summary[key] = self.session_summary[key]

        return {
            "account_id": self.account_id,
            "plugin_id": self.plugin_id,
            "display_name": self.display_name,
            "description": self.description,
            "is_default": self.is_default,
            "config": _copy_mapping(self.config),
            # credentials intentionally excluded - stored only in encrypted database
            "session_summary": safe_session_summary,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def to_runtime_context(self) -> dict[str, Any]:
        payload = {
            "plugin_id": self.plugin_id,
            "account_id": self.account_id,
            "display_name": self.display_name,
            "description": self.description,
            "is_default": self.is_default,
        }
        payload.update(_copy_mapping(self.config))
        payload.update(_copy_mapping(self.credentials))
        return payload


@dataclass(frozen=True)
class ActiveAccountPointer:
    plugin_id: str
    account_id: str
    activated_at: str = field(default_factory=utc_now_iso)

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any]) -> "ActiveAccountPointer":
        return cls(
            plugin_id=str(payload.get("plugin_id") or "").strip(),
            account_id=str(payload.get("account_id") or "").strip(),
            activated_at=str(payload.get("activated_at") or utc_now_iso()).strip(),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "plugin_id": self.plugin_id,
            "account_id": self.account_id,
            "activated_at": self.activated_at,
        }
