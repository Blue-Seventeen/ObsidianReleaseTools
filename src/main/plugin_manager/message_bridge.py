from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field, replace
from threading import RLock
from typing import Any, Callable, Mapping
from uuid import uuid4

from src.main.publish.executor import resolve_plugin_entry
from src.main.publish.tasks import utcnow_iso


def _clone(value: Any) -> Any:
    return deepcopy(value)


def _new_message_id() -> str:
    return f"msg-{uuid4().hex[:12]}"


@dataclass(frozen=True)
class PluginMessageRecord:
    """Normalized plugin-queue message stored on the platform side."""

    message_id: str
    plugin_id: str
    account_id: str = ""
    task_id: str = ""
    level: str = "info"
    category: str = "log"
    code: str = ""
    title: str = ""
    message: str = ""
    detail: str = ""
    created_at: str = field(default_factory=utcnow_iso)
    status: str = "pending"
    display: dict[str, Any] = field(default_factory=dict)
    action: dict[str, Any] | None = None
    blocks: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PluginMessageStore:
    """Base class for plugin message stores with default in-memory implementation."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._messages: dict[str, PluginMessageRecord] = {}
        self._order: list[str] = []
        self._cursors: dict[tuple[str, str, str, str], Any] = {}

    def build_cursor_key(
        self,
        *,
        plugin_id: str,
        account_id: str = "",
        task_id: str = "",
        levels: list[str] | None = None,
    ) -> tuple[str, str, str, str]:
        normalized_levels = ",".join(sorted(str(level).strip().lower() for level in (levels or []) if str(level).strip()))
        return (
            str(plugin_id or "").strip(),
            str(account_id or "").strip(),
            str(task_id or "").strip(),
            normalized_levels,
        )

    def get_cursor(self, key: tuple[str, str, str, str]) -> Any:
        with self._lock:
            return self._cursors.get(key)

    def set_cursor(self, key: tuple[str, str, str, str], cursor: Any) -> None:
        with self._lock:
            self._cursors[key] = cursor

    def upsert_messages(self, messages: list[PluginMessageRecord]) -> list[PluginMessageRecord]:
        with self._lock:
            stored: list[PluginMessageRecord] = []
            for message in messages:
                if message.message_id not in self._messages:
                    self._order.append(message.message_id)
                self._messages[message.message_id] = _clone(message)
                stored.append(_clone(message))
            return stored

    def get_message(self, message_id: str) -> PluginMessageRecord | None:
        with self._lock:
            message = self._messages.get(message_id)
            if message is None:
                return None
            return _clone(message)

    def update_message_status(self, message_ids: list[str], status: str) -> list[PluginMessageRecord]:
        with self._lock:
            updated: list[PluginMessageRecord] = []
            for message_id in message_ids:
                current = self._messages.get(message_id)
                if current is None:
                    continue
                next_record = replace(current, status=str(status or current.status).strip().lower() or current.status)
                self._messages[message_id] = next_record
                updated.append(_clone(next_record))
            return updated

    def list_messages(
        self,
        *,
        plugin_id: str | None = None,
        account_id: str | None = None,
        task_id: str | None = None,
        status: str | None = None,
    ) -> list[PluginMessageRecord]:
        with self._lock:
            messages = [self._messages[message_id] for message_id in self._order if message_id in self._messages]

        filtered: list[PluginMessageRecord] = []
        for message in messages:
            if plugin_id and message.plugin_id != plugin_id:
                continue
            if account_id and message.account_id != account_id:
                continue
            if task_id and message.task_id != task_id:
                continue
            if status and message.status != status:
                continue
            filtered.append(_clone(message))
        return filtered


class PluginMessageBridge:
    """Platform-side polling bridge for plugin runtime messages.

    This bridge can use either in-memory or persistent storage for messages,
    depending on the repository instance provided.

    For persistent storage, pass a PluginMessageDBStore instance.
    """

    def __init__(
        self,
        plugin_provider: Any,
        repository: PluginMessageStore | None = None,
        runtime_context_factory: Callable[..., dict[str, Any]] | None = None,
    ) -> None:
        self._plugin_provider = plugin_provider
        self.repository = repository or PluginMessageStore()
        self._runtime_context_factory = runtime_context_factory

    def poll_all_plugins(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Poll messages from all loaded plugins.

        This method iterates through all plugins in the plugin provider
        and polls messages from each one, aggregating the results.

        Args:
            payload: Optional parameters
                - account_id: Filter by account ID
                - task_id: Filter by task ID
                - levels: Filter by message levels

        Returns:
            Dict with aggregated results from all plugins.
        """
        request = dict(payload or {})
        all_messages: list[PluginMessageRecord] = []
        poll_results: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []

        # Get all plugins from provider
        try:
            plugins = self._get_all_plugins()
        except Exception as e:
            return {
                "ok": False,
                "error": f"Failed to get plugin list: {e}",
                "messages": [],
                "total": 0,
            }

        # Poll each plugin
        for plugin_id, plugin in plugins.items():
            try:
                poll_request = dict(request)
                poll_request["plugin_id"] = plugin_id

                plugin_messages = plugin.poll_messages(poll_request)
                normalized = self._normalize_poll_response(plugin_id, plugin_messages)
                stored = self.repository.upsert_messages(normalized["messages"])

                all_messages.extend(stored)
                poll_results.append({
                    "plugin_id": plugin_id,
                    "count": len(stored),
                    "has_more": normalized["has_more"],
                })
            except Exception as e:
                errors.append({
                    "plugin_id": plugin_id,
                    "error": str(e),
                })

        return {
            "ok": True,
            "messages": [msg.to_dict() for msg in all_messages],
            "total": len(all_messages),
            "poll_results": poll_results,
            "errors": errors,
        }

    def _get_all_plugins(self) -> dict[str, Any]:
        """Get all loaded plugins from the provider.

        Returns:
            Dict mapping plugin_id to plugin instance.
        """
        plugins: dict[str, Any] = {}

        # Try different ways to get plugins from provider
        if hasattr(self._plugin_provider, "list_plugin_records"):
            # PluginManagerService
            records = self._plugin_provider.list_plugin_records()
            for record in records:
                plugin_id = record.plugin_id
                try:
                    plugin = self._plugin_provider.get_plugin(plugin_id)
                    if plugin:
                        plugins[plugin_id] = plugin
                except Exception:
                    pass
        elif hasattr(self._plugin_provider, "list_registrations"):
            # PluginRegistry
            registrations = self._plugin_provider.list_registrations()
            for reg in registrations:
                plugin_id = reg.manifest.plugin_id
                if reg.plugin:
                    plugins[plugin_id] = reg.plugin
        elif hasattr(self._plugin_provider, "items"):
            # Dict-like
            for plugin_id, plugin in self._plugin_provider.items():
                if plugin:
                    plugins[plugin_id] = plugin

        return plugins

    def poll_plugin_messages(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        request = dict(payload or {})
        plugin_id = str(request.get("plugin_id") or "").strip()
        if not plugin_id:
            raise ValueError("plugin_id is required to poll plugin messages.")

        account_id = str(request.get("account_id") or "").strip()
        task_id = str(request.get("task_id") or "").strip()
        levels = [str(level) for level in (request.get("levels") or [])]
        cursor_key = self.repository.build_cursor_key(
            plugin_id=plugin_id,
            account_id=account_id,
            task_id=task_id,
            levels=levels,
        )

        if "cursor" not in request:
            request["cursor"] = self.repository.get_cursor(cursor_key)

        plugin = resolve_plugin_entry(self._plugin_provider, plugin_id)
        response = plugin.poll_messages(request)
        normalized = self._normalize_poll_response(plugin_id, response)
        stored_messages = self.repository.upsert_messages(normalized["messages"])
        self.repository.set_cursor(cursor_key, normalized["next_cursor"])

        return {
            "ok": True,
            "plugin_id": plugin_id,
            "messages": [message.to_dict() for message in stored_messages],
            "next_cursor": normalized["next_cursor"],
            "has_more": normalized["has_more"],
            "queue_state": normalized["queue_state"],
        }

    def ack_plugin_messages(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        request = dict(payload or {})
        message_ids = [str(message_id) for message_id in (request.get("message_ids") or []) if str(message_id).strip()]
        if not message_ids:
            raise ValueError("message_ids is required to acknowledge plugin messages.")

        plugin_id = str(request.get("plugin_id") or "").strip()
        if not plugin_id:
            plugin_id = self._infer_plugin_id_from_messages(message_ids)

        status = str(request.get("status") or "acknowledged").strip().lower() or "acknowledged"
        plugin = resolve_plugin_entry(self._plugin_provider, plugin_id)
        response = plugin.ack_messages({"message_ids": message_ids, "status": status})
        acknowledged_message_ids = self._normalize_ack_message_ids(response, message_ids)
        updated_messages = self.repository.update_message_status(acknowledged_message_ids, status)

        return {
            "ok": bool((response or {}).get("ok", True)),
            "plugin_id": plugin_id,
            "acknowledged_message_ids": acknowledged_message_ids,
            "status": status,
            "messages": [message.to_dict() for message in updated_messages],
            "response": dict(response or {}),
        }

    def invoke_action_callback(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        request = dict(payload or {})
        message_id = str(request.get("message_id") or "").strip()
        callback_name = str(request.get("callback_name") or "").strip()
        callback_payload = request.get("callback_payload")
        if not isinstance(callback_payload, Mapping):
            callback_payload = {}

        plugin_id = str(request.get("plugin_id") or "").strip()
        if message_id:
            message = self.repository.get_message(message_id)
            if message is None:
                raise KeyError(f"Plugin message {message_id!r} was not found.")
            plugin_id = plugin_id or message.plugin_id
            action = message.action or {}
            if not callback_name:
                callback_name = str(action.get("callback_name") or "").strip()
            if not callback_payload:
                nested_payload = action.get("callback_payload")
                if isinstance(nested_payload, Mapping):
                    callback_payload = dict(nested_payload)

        if not plugin_id:
            raise ValueError("plugin_id is required to invoke a plugin action callback.")
        if not callback_name:
            raise ValueError("callback_name is required to invoke a plugin action callback.")

        plugin = resolve_plugin_entry(self._plugin_provider, plugin_id)
        plugin_callback_payload = dict(callback_payload)
        plugin_callback_payload.update(
            self._build_runtime_context(
                plugin_id=plugin_id,
                callback_name=callback_name,
                callback_payload=callback_payload,
            )
        )
        response = plugin.invoke_action_callback(
            {
                "callback_name": callback_name,
                "callback_payload": plugin_callback_payload,
            }
        )
        return {
            "ok": bool((response or {}).get("ok", True)),
            "plugin_id": plugin_id,
            "callback_name": callback_name,
            "callback_payload": dict(callback_payload),
            "response": dict(response or {}),
        }

    def _build_runtime_context(
        self,
        *,
        plugin_id: str,
        callback_name: str,
        callback_payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if self._runtime_context_factory is None:
            return {}
        try:
            return dict(
                self._runtime_context_factory(
                    plugin_id=plugin_id,
                    account_id=str(callback_payload.get("account_id") or "").strip(),
                    task_id=str(callback_payload.get("task_id") or "").strip(),
                    payload={
                        "callback_name": callback_name,
                        **dict(callback_payload),
                    },
                )
                or {}
            )
        except Exception:
            return {}

    def list_messages(
        self,
        *,
        plugin_id: str | None = None,
        account_id: str | None = None,
        task_id: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        messages = self.repository.list_messages(
            plugin_id=plugin_id,
            account_id=account_id,
            task_id=task_id,
            status=status,
        )
        return {
            "ok": True,
            "messages": [message.to_dict() for message in messages],
            "total": len(messages),
        }

    def delete_messages(self, message_ids: list[str]) -> dict[str, Any]:
        """Delete messages from both plugin and platform store.

        Args:
            message_ids: List of message IDs to delete

        Returns:
            Dict with deleted count
        """
        from src.main.publish.message_store import PluginMessageResourceStore

        if not message_ids:
            return {"ok": True, "deleted_count": 0}

        # Group messages by plugin_id
        messages = self.repository.list_messages()
        plugin_message_map: dict[str, list[str]] = {}
        for msg in messages:
            if msg.message_id in message_ids:
                plugin_id = msg.plugin_id
                if plugin_id not in plugin_message_map:
                    plugin_message_map[plugin_id] = []
                plugin_message_map[plugin_id].append(msg.message_id)

        # Notify each plugin to delete their messages
        for plugin_id, ids in plugin_message_map.items():
            try:
                plugin = resolve_plugin_entry(self._plugin_provider, plugin_id)
                if hasattr(plugin, "delete_messages"):
                    plugin.delete_messages({"message_ids": ids})
            except Exception:
                pass  # Continue even if plugin deletion fails

        # Delete associated resources (QR codes, etc.)
        try:
            resource_store = PluginMessageResourceStore()
            for message_id in message_ids:
                resource_store.delete_resources_by_message(message_id)
        except Exception:
            pass  # Continue even if resource deletion fails

        # Delete from platform database
        deleted_count = self.repository.delete_messages(message_ids)

        return {
            "ok": True,
            "deleted_count": deleted_count,
            "deleted_message_ids": message_ids,
        }

    def clear_all_messages(self) -> dict[str, Any]:
        """Clear all messages from both plugin and platform store.

        Returns:
            Dict with deleted count
        """
        # Get all message IDs
        messages = self.repository.list_messages()
        all_ids = [msg.message_id for msg in messages]

        if not all_ids:
            return {"ok": True, "deleted_count": 0}

        return self.delete_messages(all_ids)

    def clear_read_messages(self) -> dict[str, Any]:
        """Clear all read messages (status != 'pending') from both plugin and platform store.

        Returns:
            Dict with deleted count
        """
        # Get all read message IDs (status is not 'pending')
        messages = self.repository.list_messages()
        read_ids = [msg.message_id for msg in messages if msg.status != "pending"]

        if not read_ids:
            return {"ok": True, "deleted_count": 0}

        return self.delete_messages(read_ids)

    def _normalize_poll_response(self, plugin_id: str, response: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(response, Mapping):
            raise TypeError("poll_messages(payload) must return a mapping.")

        payload = dict(response)
        if isinstance(payload.get("result"), Mapping) and "messages" in payload.get("result", {}):
            queue_payload = dict(payload.get("result") or {})
        else:
            queue_payload = payload

        raw_messages = queue_payload.get("messages")
        if not isinstance(raw_messages, list):
            raw_messages = []

        normalized_messages = [self._normalize_message(plugin_id, raw_message) for raw_message in raw_messages]
        queue_state = queue_payload.get("queue_state")
        if not isinstance(queue_state, Mapping):
            queue_state = {}

        return {
            "messages": normalized_messages,
            "next_cursor": queue_payload.get("next_cursor"),
            "has_more": bool(queue_payload.get("has_more", False)),
            "queue_state": dict(queue_state),
        }

    def _normalize_message(self, plugin_id: str, raw_message: Any) -> PluginMessageRecord:
        if not isinstance(raw_message, Mapping):
            raise TypeError("Plugin messages must be mappings.")

        payload = dict(raw_message)
        action = payload.get("action")
        if action is not None and not isinstance(action, Mapping):
            action = {}
        display = payload.get("display")
        if not isinstance(display, Mapping):
            display = {}
        blocks = payload.get("blocks")
        if not isinstance(blocks, Mapping):
            blocks = {}

        return PluginMessageRecord(
            message_id=str(payload.get("message_id") or "").strip() or _new_message_id(),
            plugin_id=str(payload.get("plugin_id") or plugin_id).strip() or plugin_id,
            account_id=str(payload.get("account_id") or "").strip(),
            task_id=str(payload.get("task_id") or "").strip(),
            level=str(payload.get("level") or "info").strip().lower() or "info",
            category=str(payload.get("category") or "log").strip().lower() or "log",
            code=str(payload.get("code") or "").strip(),
            title=str(payload.get("title") or "").strip(),
            message=str(payload.get("message") or "").strip(),
            detail=str(payload.get("detail") or "").strip(),
            created_at=str(payload.get("created_at") or utcnow_iso()).strip() or utcnow_iso(),
            status=str(payload.get("status") or "pending").strip().lower() or "pending",
            display=dict(display),
            action=dict(action) if isinstance(action, Mapping) else None,
            blocks=dict(blocks),
            raw=_clone(payload),
        )

    def _normalize_ack_message_ids(self, response: Mapping[str, Any] | None, fallback: list[str]) -> list[str]:
        if not isinstance(response, Mapping):
            return list(fallback)
        message_ids = response.get("acknowledged_message_ids")
        if not isinstance(message_ids, list):
            return list(fallback)
        return [str(message_id) for message_id in message_ids if str(message_id).strip()]

    def _infer_plugin_id_from_messages(self, message_ids: list[str]) -> str:
        plugin_ids = {
            message.plugin_id
            for message_id in message_ids
            for message in [self.repository.get_message(message_id)]
            if message is not None
        }
        if not plugin_ids:
            raise ValueError("plugin_id is required when messages are not known to the platform message store.")
        if len(plugin_ids) > 1:
            raise ValueError("All acknowledged messages must belong to the same plugin.")
        return next(iter(plugin_ids))


__all__ = ["PluginMessageBridge", "PluginMessageRecord", "PluginMessageStore", "_new_message_id"]
