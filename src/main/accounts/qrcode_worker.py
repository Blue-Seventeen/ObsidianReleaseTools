"""Platform QR-login worker.

The platform owns task state, browser lifecycle, and credential persistence.
Plugins own the target platform login page behavior.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from src.main.accounts.qrcode_login_service import (
    QrcodeLoginService,
    QrcodeLoginStatus,
)
from src.main.browser.service import PlatformBrowserProvider, PlatformBrowserSession
from src.main.config.schema import get_resource_root

logger = logging.getLogger(__name__)

POLL_INTERVAL = 1.0
LOGIN_TIMEOUT = 600

PLUGIN_STATUS_TO_PLATFORM = {
    "browser_opening": QrcodeLoginStatus.BROWSER_OPENING,
    "opening": QrcodeLoginStatus.BROWSER_OPENING,
    "wait_scan": QrcodeLoginStatus.WAITING_SCAN,
    "waiting": QrcodeLoginStatus.WAITING_SCAN,
    "waiting_scan": QrcodeLoginStatus.WAITING_SCAN,
    "scanned": QrcodeLoginStatus.SCANNED,
    "logged_in": QrcodeLoginStatus.LOGGED_IN,
    "success": QrcodeLoginStatus.LOGGED_IN,
    "expired": QrcodeLoginStatus.EXPIRED,
    "cancelled": QrcodeLoginStatus.CANCELLED,
    "canceled": QrcodeLoginStatus.CANCELLED,
    "error": QrcodeLoginStatus.ERROR,
    "failed": QrcodeLoginStatus.ERROR,
}


def _normalize_status(value: Any) -> str:
    return str(value or "").strip().lower()


def _as_mapping(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _standard_failure(code: str, message: str) -> dict[str, Any]:
    return {
        "ok": False,
        "code": code,
        "message": message,
        "result": {},
        "task": {},
        "challenge": None,
        "errors": [{"code": code, "message": message}],
        "meta": {},
    }


class QrcodeLoginWorker:
    """Run a QR login task in a background thread."""

    def __init__(
        self,
        plugin_manager: Any,
        account_service: Any,
        qrcode_service: QrcodeLoginService | None = None,
        browser_provider: PlatformBrowserProvider | None = None,
        browser_manager: Any = None,
    ) -> None:
        self._plugin_manager = plugin_manager
        self._account_service = account_service
        self._qrcode_service = qrcode_service or QrcodeLoginService()
        self._browser_provider = browser_provider
        self._legacy_browser_manager = browser_manager
        self._threads: dict[str, threading.Thread] = {}
        self._threads_lock = threading.RLock()
        self._stop_flags: dict[str, bool] = {}
        self._task_sessions: dict[str, PlatformBrowserSession] = {}

    def start_task(self, task_id: str) -> bool:
        """Start a background thread for the login task."""

        with self._threads_lock:
            if task_id in self._threads:
                return False

            self._stop_flags[task_id] = False
            thread = threading.Thread(
                target=self._run_login_flow,
                args=(task_id,),
                name=f"qrcode-login-{task_id}",
                daemon=True,
            )
            self._threads[task_id] = thread
            thread.start()
            return True

    def stop_task(self, task_id: str) -> bool:
        """Signal a task to stop."""

        with self._threads_lock:
            if task_id in self._stop_flags:
                self._stop_flags[task_id] = True
                return True
            return False

    def is_task_running(self, task_id: str) -> bool:
        """Check whether a task thread is active."""

        with self._threads_lock:
            return task_id in self._threads and self._threads[task_id].is_alive()

    def _should_stop(self, task_id: str) -> bool:
        with self._threads_lock:
            return self._stop_flags.get(task_id, False)

    def _run_login_flow(self, task_id: str) -> None:
        try:
            self._execute_login_flow(task_id)
        except Exception as exc:
            logger.exception("QR login task %s failed", task_id)
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=str(exc),
            )
        finally:
            with self._threads_lock:
                self._threads.pop(task_id, None)
                self._stop_flags.pop(task_id, None)
            self._cleanup_browser_session(task_id)

    def _execute_login_flow(self, task_id: str) -> None:
        task = self._qrcode_service.get_task(task_id)
        if task is None:
            logger.warning("QR login task %s not found", task_id)
            return

        plugin = self._get_plugin(task.plugin_id)
        if plugin is None:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"Plugin not found: {task.plugin_id}",
            )
            return

        if not self._plugin_supports_qrcode(plugin):
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message="Plugin does not support QR code login.",
            )
            return

        if self._browser_provider is None:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message="Platform browser provider is not available.",
            )
            return

        self._qrcode_service.update_task(
            task_id,
            status=QrcodeLoginStatus.BROWSER_OPENING,
            status_text="Opening platform-managed browser session...",
        )

        try:
            session = self._create_browser_session(task.plugin_id, task.account_id, task_id)
            self._task_sessions[task_id] = session
            browser = session.get_browser()
            tab = session.latest_tab()
        except Exception as exc:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"Unable to open browser session: {exc}",
            )
            return

        qr_path = self._qr_image_path(task_id)
        payload = self._build_plugin_payload(
            task_id=task_id,
            task=task,
            session=session,
            browser=browser,
            tab=tab,
            qr_path=qr_path,
        )

        start_response = self._call_plugin_method(plugin, "start_qrcode_login", payload)
        if not self._apply_plugin_response(task_id, start_response):
            return
        if self._is_task_final(task_id):
            return

        start_time = time.time()
        while True:
            if time.time() - start_time > LOGIN_TIMEOUT:
                self._qrcode_service.update_task(
                    task_id,
                    status=QrcodeLoginStatus.ERROR,
                    error_message="QR login timed out.",
                )
                return

            if self._should_stop(task_id):
                self._cancel_plugin_task(plugin, task_id)
                self._qrcode_service.update_task(
                    task_id,
                    status=QrcodeLoginStatus.CANCELLED,
                    status_text="QR login was cancelled.",
                )
                return

            current_task = self._qrcode_service.get_task(task_id)
            if current_task is None:
                return
            if current_task.status == QrcodeLoginStatus.CANCELLED:
                self._cancel_plugin_task(plugin, task_id)
                return

            poll_response = self._call_plugin_method(plugin, "poll_qrcode_login", payload)
            if not self._apply_plugin_response(task_id, poll_response):
                return
            if self._is_task_final(task_id):
                return

            time.sleep(POLL_INTERVAL)

    def _get_plugin(self, plugin_id: str) -> Any:
        try:
            return self._plugin_manager.get_plugin(plugin_id)
        except Exception as exc:
            logger.error("Failed to get plugin %s: %s", plugin_id, exc)
            return None

    def _plugin_supports_qrcode(self, plugin: Any) -> bool:
        if not callable(getattr(plugin, "start_qrcode_login", None)):
            return False
        if not callable(getattr(plugin, "poll_qrcode_login", None)):
            return False
        try:
            capabilities = plugin.get_capabilities()
        except Exception:
            return True
        qrcode_login = capabilities.get("qrcode_login")
        challenge_types = capabilities.get("challenge_types", [])
        return bool(qrcode_login) or "qrcode" in challenge_types

    def _create_browser_session(
        self,
        plugin_id: str,
        account_id: str | None,
        task_id: str,
    ) -> PlatformBrowserSession:
        assert self._browser_provider is not None
        if callable(getattr(self._browser_provider, "create_task_session", None)):
            return self._browser_provider.create_task_session(
                plugin_id=plugin_id,
                account_id=account_id or "new-account",
                task_id=task_id,
                headless=False,
                incognito=False,
            )
        profile_path = (
            Path(getattr(self._browser_provider, "state_root", get_resource_root() / "state"))
            / "browser_profiles"
            / "_temporary"
            / plugin_id.replace("/", "_")
            / task_id
        )
        return self._browser_provider.get_session(
            plugin_id=plugin_id,
            account_id=f"task_{task_id}",
            profile_path=str(profile_path),
            headless=False,
            incognito=False,
            reuse=False,
            delete_profile_on_close=True,
        )

    def _build_plugin_payload(
        self,
        *,
        task_id: str,
        task: Any,
        session: PlatformBrowserSession,
        browser: Any,
        tab: Any,
        qr_path: Path,
    ) -> dict[str, Any]:
        return {
            "task_id": task_id,
            "plugin_id": task.plugin_id,
            "account_id": task.account_id or "",
            "display_name": task.display_name or "",
            "browser_session": session,
            "browser": browser,
            "tab": tab,
            "qr_save_path": str(qr_path),
            "browser_context": {
                "managed_by": "platform",
                "plugin_id": task.plugin_id,
                "account_id": task.account_id or "",
                "task_id": task_id,
                "profile_path": session.profile_path,
            },
        }

    def _call_plugin_method(self, plugin: Any, method_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        method = getattr(plugin, method_name, None)
        if not callable(method):
            return _standard_failure(
                "PLUGIN_QRCODE_METHOD_MISSING",
                f"Plugin does not implement {method_name}.",
            )
        try:
            response = method(payload)
        except Exception as exc:
            logger.exception("Plugin QR login method %s failed", method_name)
            return _standard_failure("PLUGIN_QRCODE_METHOD_ERROR", str(exc))
        if not isinstance(response, Mapping):
            return _standard_failure(
                "PLUGIN_QRCODE_INVALID_RESPONSE",
                f"Plugin {method_name} returned {type(response).__name__}.",
            )
        return dict(response)

    def _apply_plugin_response(self, task_id: str, response: Mapping[str, Any]) -> bool:
        response = dict(response or {})
        ok = bool(response.get("ok", False))
        result = _as_mapping(response.get("result"))
        task_payload = _as_mapping(response.get("task"))
        challenge = _as_mapping(response.get("challenge"))
        challenge_payload = _as_mapping(challenge.get("payload"))

        raw_status = (
            task_payload.get("status")
            or result.get("status")
            or challenge_payload.get("status")
            or ("error" if not ok else "waiting_scan")
        )
        status = PLUGIN_STATUS_TO_PLATFORM.get(_normalize_status(raw_status), QrcodeLoginStatus.WAITING_SCAN)
        status_text = (
            task_payload.get("status_text")
            or result.get("status_text")
            or response.get("message")
            or status.value
        )
        qr_image_path = (
            result.get("qr_image_path")
            or task_payload.get("qr_image_path")
            or challenge_payload.get("qr_image_path")
        )
        expires_at = None
        if qr_image_path and status == QrcodeLoginStatus.WAITING_SCAN:
            expires_at = datetime.now(timezone.utc) + timedelta(
                seconds=QrcodeLoginService.QR_CODE_TIMEOUT_SECONDS
            )

        if not ok:
            status = QrcodeLoginStatus.ERROR

        self._qrcode_service.update_task(
            task_id,
            status=status,
            status_text=str(status_text or status.value),
            qr_image_path=str(qr_image_path) if qr_image_path else None,
            qr_expires_at=expires_at,
            error_message=None if ok else str(response.get("message") or "Plugin QR login failed."),
        )

        if status == QrcodeLoginStatus.LOGGED_IN:
            self._save_successful_login(task_id, response)
        return status != QrcodeLoginStatus.ERROR

    def _save_successful_login(self, task_id: str, response: Mapping[str, Any]) -> None:
        task = self._qrcode_service.get_task(task_id)
        if task is None:
            return

        result = _as_mapping(response.get("result"))
        credentials = _as_mapping(result.get("credentials"))
        session_summary = _as_mapping(result.get("session_summary"))
        account_id = str(result.get("account_id") or task.account_id or f"acct_{uuid.uuid4().hex[:12]}")
        display_name = str(result.get("display_name") or task.display_name or "QR Login Account")

        if not credentials:
            credentials = {
                "login_method": "qrcode",
                "logged_in_at": datetime.now(timezone.utc).isoformat(),
            }
        if not session_summary:
            session_summary = {"login_method": "qrcode", "status": "logged_in"}

        self._account_service.upsert_account(
            plugin_id=task.plugin_id,
            account_id=account_id,
            display_name=display_name,
            credentials=credentials,
            session_summary=session_summary,
            config={"status": "online"},
        )
        self._qrcode_service.update_task(
            task_id,
            account_id=account_id,
            display_name=display_name,
            credentials=credentials,
            session_summary=session_summary,
            status_text="QR login succeeded and account credentials were saved.",
        )

    def _cancel_plugin_task(self, plugin: Any, task_id: str) -> None:
        method = getattr(plugin, "cancel_qrcode_login", None)
        if not callable(method):
            return
        try:
            method({"task_id": task_id})
        except Exception:
            logger.warning("Plugin QR login cancellation failed for task %s", task_id, exc_info=True)

    def _is_task_final(self, task_id: str) -> bool:
        task = self._qrcode_service.get_task(task_id)
        if task is None:
            return True
        return task.status in (
            QrcodeLoginStatus.LOGGED_IN,
            QrcodeLoginStatus.ERROR,
            QrcodeLoginStatus.CANCELLED,
        )

    def _qr_image_path(self, task_id: str) -> Path:
        qr_dir = get_resource_root() / "state" / "qrcode"
        qr_dir.mkdir(parents=True, exist_ok=True)
        return qr_dir / f"{task_id}.png"

    def _cleanup_browser_session(self, task_id: str) -> None:
        session = self._task_sessions.pop(task_id, None)
        if session is None:
            return
        provider = session.provider
        try:
            if callable(getattr(provider, "release_session", None)):
                provider.release_session(session, close=True)
            else:
                session.close()
        except Exception:
            logger.warning("Failed to release browser session for task %s", task_id, exc_info=True)
