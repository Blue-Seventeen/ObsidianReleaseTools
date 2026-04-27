from __future__ import annotations

import time
from copy import deepcopy
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_ts() -> int:
    return int(time.time())


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _clone(value: Any) -> Any:
    return deepcopy(value)


class WechatPluginTaskStore:
    """Small in-process task store for plugin-side task snapshots."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._tasks: dict[str, dict[str, Any]] = {}

    def upsert(self, task_id: str, **changes: Any) -> dict[str, Any]:
        with self._lock:
            now = _utc_ts()
            task = dict(self._tasks.get(task_id) or {})
            task.setdefault("task_id", task_id)
            task.setdefault("created_at", now)
            task.update({key: _clone(value) for key, value in changes.items()})
            task["updated_at"] = now
            self._tasks[task_id] = task
            return _clone(task)

    def get(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            task = self._tasks.get(task_id)
            return _clone(task) if task else None


class WechatPluginMessageQueue:
    """Cursor-based in-process message queue exposed through poll_messages()."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._sequence = 0
        self._messages: list[dict[str, Any]] = []

    def add(
        self,
        *,
        plugin_id: str,
        account_id: str = "",
        task_id: str = "",
        level: str = "info",
        category: str = "log",
        code: str = "",
        title: str = "",
        message: str = "",
        detail: str = "",
        action: dict[str, Any] | None = None,
        display: dict[str, Any] | None = None,
        blocks: dict[str, Any] | None = None,
        raw: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            self._sequence += 1
            payload = {
                "sequence": self._sequence,
                "message_id": _new_id("wechat-msg"),
                "plugin_id": str(plugin_id or "").strip(),
                "account_id": str(account_id or "").strip(),
                "task_id": str(task_id or "").strip(),
                "level": str(level or "info").strip().lower() or "info",
                "category": str(category or "log").strip().lower() or "log",
                "code": str(code or "").strip(),
                "title": str(title or "").strip(),
                "message": str(message or "").strip(),
                "detail": str(detail or "").strip(),
                "created_at": str(_utc_ts()),
                "status": "pending",
                "display": _clone(display or {}),
                "action": _clone(action) if action else None,
                "blocks": _clone(blocks or {}),
                "raw": _clone(raw or {}),
            }
            self._messages.append(payload)
            return _clone(payload)

    def poll(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        request = dict(payload or {})
        cursor = self._coerce_cursor(request.get("cursor"))
        account_id = str(request.get("account_id") or "").strip()
        task_id = str(request.get("task_id") or "").strip()
        levels = {
            str(level).strip().lower()
            for level in (request.get("levels") or [])
            if str(level).strip()
        }

        with self._lock:
            messages = []
            next_cursor = cursor
            for message in self._messages:
                sequence = int(message.get("sequence") or 0)
                if sequence <= cursor:
                    continue
                if account_id and message.get("account_id") != account_id:
                    continue
                if task_id and message.get("task_id") != task_id:
                    continue
                if levels and str(message.get("level") or "").lower() not in levels:
                    continue
                messages.append(self._public_message(message))
                next_cursor = max(next_cursor, sequence)

            pending_count = sum(1 for message in self._messages if message.get("status") == "pending")

        return {
            "ok": True,
            "messages": messages,
            "next_cursor": next_cursor,
            "has_more": False,
            "queue_state": {
                "pending_count": pending_count,
                "working": pending_count > 0,
            },
        }

    def ack(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        request = dict(payload or {})
        message_ids = {
            str(message_id).strip()
            for message_id in (request.get("message_ids") or [])
            if str(message_id).strip()
        }
        status = str(request.get("status") or "acknowledged").strip().lower() or "acknowledged"

        with self._lock:
            acknowledged: list[str] = []
            for message in self._messages:
                if message.get("message_id") in message_ids:
                    message["status"] = status
                    acknowledged.append(str(message["message_id"]))

        return {
            "ok": True,
            "acknowledged_message_ids": acknowledged,
            "status": status,
        }

    def _public_message(self, message: dict[str, Any]) -> dict[str, Any]:
        payload = _clone(message)
        payload.pop("sequence", None)
        return payload

    def _coerce_cursor(self, value: Any) -> int:
        try:
            return max(0, int(value or 0))
        except Exception:
            return 0


DEFAULT_TASK_STORE = WechatPluginTaskStore()
DEFAULT_MESSAGE_QUEUE = WechatPluginMessageQueue()


__all__ = [
    "DEFAULT_MESSAGE_QUEUE",
    "DEFAULT_TASK_STORE",
    "WechatPluginMessageQueue",
    "WechatPluginTaskStore",
]
