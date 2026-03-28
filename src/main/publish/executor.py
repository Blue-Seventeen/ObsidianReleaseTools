from __future__ import annotations

from typing import Any, Mapping


class PublishExecutionError(RuntimeError):
    """Raised when plugin execution fails before a stable task result exists."""


def resolve_plugin_entry(plugin_provider: Any, plugin_id: str) -> Any:
    """Resolve a plugin entry object from a mapping, callback, or service."""

    actual_plugin_id = str(plugin_id or "").strip()
    if not actual_plugin_id:
        raise KeyError("plugin_id is required.")

    if isinstance(plugin_provider, Mapping):
        plugin = plugin_provider.get(actual_plugin_id)
        if plugin is None:
            raise KeyError(f"Plugin {actual_plugin_id!r} was not found.")
        return plugin

    getter = getattr(plugin_provider, "get_plugin", None)
    if callable(getter):
        plugin = getter(actual_plugin_id)
        if plugin is None:
            raise KeyError(f"Plugin {actual_plugin_id!r} was not found.")
        return plugin

    getter = getattr(plugin_provider, "get", None)
    if callable(getter):
        plugin = getter(actual_plugin_id)
        if plugin is None:
            raise KeyError(f"Plugin {actual_plugin_id!r} was not found.")
        return plugin

    if callable(plugin_provider):
        plugin = plugin_provider(actual_plugin_id)
        if plugin is None:
            raise KeyError(f"Plugin {actual_plugin_id!r} was not found.")
        return plugin

    raise TypeError("plugin_provider must be a mapping, callback, or expose get_plugin(plugin_id).")


def normalize_plugin_response(response: Any) -> dict[str, Any]:
    """Coerce plugin return values into the shared response envelope."""

    if not isinstance(response, Mapping):
        raise TypeError("Plugin responses must be mappings.")

    payload = dict(response)
    has_standard_keys = any(
        key in payload for key in ("result", "task", "challenge", "errors", "meta", "code", "message")
    )

    if has_standard_keys:
        result = payload.get("result")
        if result is None:
            result = {}
        if not isinstance(result, Mapping):
            result = {"value": result}

        task = payload.get("task")
        if not isinstance(task, Mapping):
            task = {}

        challenge = payload.get("challenge")
        if challenge is not None and not isinstance(challenge, Mapping):
            challenge = {"value": challenge}

        errors = payload.get("errors")
        if not isinstance(errors, list):
            errors = []

        meta = payload.get("meta")
        if not isinstance(meta, Mapping):
            meta = {}

        ok = bool(payload.get("ok", True))
        return {
            "ok": ok,
            "code": str(payload.get("code") or ("OK" if ok else "ERROR")).strip() or ("OK" if ok else "ERROR"),
            "message": str(payload.get("message") or "").strip(),
            "result": dict(result),
            "task": dict(task),
            "challenge": dict(challenge) if isinstance(challenge, Mapping) else None,
            "errors": list(errors),
            "meta": dict(meta),
            "raw": payload,
        }

    ok = bool(payload.get("ok", True))
    return {
        "ok": ok,
        "code": str(payload.get("code") or ("OK" if ok else "ERROR")).strip() or ("OK" if ok else "ERROR"),
        "message": str(payload.get("message") or "").strip(),
        "result": payload,
        "task": {},
        "challenge": None,
        "errors": [],
        "meta": {},
        "raw": payload,
    }


def inspect_session_ready(snapshot: Any) -> bool | None:
    """Best-effort detection of whether a plugin session is already authenticated."""

    if not isinstance(snapshot, Mapping):
        return None

    if "logged_in" in snapshot:
        return bool(snapshot.get("logged_in"))

    state = snapshot.get("state")
    if isinstance(state, Mapping):
        result = inspect_session_ready(state)
        if result is not None:
            return result

    result_section = snapshot.get("result")
    if isinstance(result_section, Mapping):
        result = inspect_session_ready(result_section)
        if result is not None:
            return result

    return None


class PluginExecutor:
    """Thin adapter around the stable plugin-entry contract."""

    def __init__(self, plugin_provider: Any) -> None:
        self._plugin_provider = plugin_provider

    def resolve(self, plugin_id: str) -> Any:
        return resolve_plugin_entry(self._plugin_provider, plugin_id)

    def get_capabilities(self, plugin: Any) -> dict[str, Any]:
        getter = getattr(plugin, "get_capabilities", None)
        if not callable(getter):
            return {}
        response = getter()
        if not isinstance(response, Mapping):
            return {}
        return dict(response)

    def validate_publish_payload(self, plugin: Any, payload: dict[str, Any]) -> dict[str, Any]:
        method = getattr(plugin, "validate_publish_payload", None)
        if not callable(method):
            raise PublishExecutionError("Plugin does not expose validate_publish_payload(payload).")
        return normalize_plugin_response(method(dict(payload)))

    def activate_account(self, plugin: Any, account_payload: dict[str, Any] | None = None) -> dict[str, Any]:
        account_payload = dict(account_payload or {})
        if not account_payload:
            getter = getattr(plugin, "get_active_account", None)
            if callable(getter):
                return normalize_plugin_response(getter())
            return normalize_plugin_response({"ok": True, "result": {}})

        method = getattr(plugin, "activate_account", None)
        if not callable(method):
            raise PublishExecutionError("Plugin does not expose activate_account(payload).")
        return normalize_plugin_response(method(account_payload))

    def ensure_session(self, plugin: Any, login_payload: dict[str, Any]) -> dict[str, Any]:
        getter = getattr(plugin, "get_session_state", None)
        if not callable(getter):
            return {"session": {}, "login_response": None}

        session_snapshot = getter()
        ready = inspect_session_ready(session_snapshot)
        login_response = None
        if ready is False:
            login = getattr(plugin, "login", None)
            if not callable(login):
                raise PublishExecutionError("Plugin session is not ready and login(payload) is unavailable.")
            login_response = normalize_plugin_response(login(dict(login_payload)))
            if not login_response.get("ok", False):
                raise PublishExecutionError(login_response.get("message") or "Plugin login failed.")
            session_snapshot = login_response.get("result") or session_snapshot

        if not isinstance(session_snapshot, Mapping):
            session_snapshot = {}
        return {
            "session": dict(session_snapshot),
            "login_response": login_response,
        }

    def transform_content(self, plugin: Any, payload: dict[str, Any]) -> dict[str, Any]:
        method = getattr(plugin, "transform_content", None)
        if not callable(method):
            raise PublishExecutionError("Plugin does not expose transform_content(payload).")
        return normalize_plugin_response(method(dict(payload)))

    def choose_publish_method(self, plugin: Any, publish_mode: str) -> str:
        normalized_mode = str(publish_mode or "").strip().lower()
        capabilities = self.get_capabilities(plugin)
        publish_modes = {
            str(mode).strip().lower()
            for mode in capabilities.get("publish_modes", [])
            if str(mode).strip()
        }

        def has_method(name: str) -> bool:
            return callable(getattr(plugin, name, None))

        if normalized_mode in {"draft", "create_draft"}:
            if has_method("create_draft"):
                return "create_draft"
            if has_method("publish_draft"):
                return "publish_draft"
            return "publish"

        if normalized_mode == "publish_draft":
            if has_method("publish_draft"):
                return "publish_draft"
            if has_method("create_draft"):
                return "create_draft"
            return "publish"

        if normalized_mode in {"one_click", "publish_one_click"}:
            if has_method("publish_one_click") and (not publish_modes or "one_click" in publish_modes):
                return "publish_one_click"
            if has_method("create_draft"):
                return "create_draft"
            if has_method("publish_draft"):
                return "publish_draft"
            return "publish"

        if normalized_mode in {"direct", "publish"}:
            if has_method("publish") and (not publish_modes or "direct" in publish_modes or "publish" in publish_modes):
                return "publish"
            if has_method("publish_one_click") and "one_click" in publish_modes:
                return "publish_one_click"
            if has_method("create_draft"):
                return "create_draft"
            if has_method("publish_draft"):
                return "publish_draft"
            return "publish"

        if has_method("publish_one_click") and "one_click" in publish_modes:
            return "publish_one_click"
        if has_method("publish") and ("direct" in publish_modes or "publish" in publish_modes or not publish_modes):
            return "publish"
        if has_method("create_draft"):
            return "create_draft"
        if has_method("publish_draft"):
            return "publish_draft"
        if has_method("publish"):
            return "publish"

        raise PublishExecutionError("No compatible publish method is available on the plugin entry.")

    def execute_publish(self, plugin: Any, payload: dict[str, Any], publish_mode: str) -> dict[str, Any]:
        method_name = self.choose_publish_method(plugin, publish_mode)
        method = getattr(plugin, method_name, None)
        if not callable(method):
            raise PublishExecutionError(f"Plugin method {method_name} is not callable.")
        return {
            "method": method_name,
            "response": normalize_plugin_response(method(dict(payload))),
        }

    def resolve_challenge(self, plugin: Any, payload: dict[str, Any]) -> dict[str, Any]:
        method = getattr(plugin, "resolve_challenge", None)
        if not callable(method):
            raise PublishExecutionError("Plugin does not expose resolve_challenge(payload).")
        return normalize_plugin_response(method(dict(payload)))

    def get_task(self, plugin: Any, plugin_task_id: str) -> dict[str, Any]:
        method = getattr(plugin, "get_task", None)
        if not callable(method):
            raise PublishExecutionError("Plugin does not expose get_task(task_id).")
        return normalize_plugin_response(method(str(plugin_task_id)))


__all__ = [
    "PluginExecutor",
    "PublishExecutionError",
    "inspect_session_ready",
    "normalize_plugin_response",
    "resolve_plugin_entry",
]
