from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

from common.constants import TMP_DIR


ServiceFactory = Callable[..., Any]


@dataclass
class QrcodeRuntimeTask:
    task_id: str
    account_id: str
    display_name: str
    service: Any
    tab: Any
    qr_image_path: str


class WechatQrcodeLoginRuntime:
    """Wechat-specific QR login contract adapter.

    The platform injects browser objects. This adapter owns WeChat selectors,
    QR screenshots, status detection, and session extraction.
    """

    def __init__(self, service_factory: ServiceFactory) -> None:
        self._service_factory = service_factory
        self._tasks: dict[str, QrcodeRuntimeTask] = {}

    def start(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(payload or {})
        task_id = str(payload.get("task_id") or "").strip()
        if not task_id:
            return self._envelope(False, "WECHAT_QRCODE_TASK_ID_REQUIRED", "task_id is required.")

        browser = payload.get("browser")
        tab = payload.get("tab")
        service = self._service_factory(browser=browser, tab=tab)
        try:
            target_tab = service.ensure_session(tab=tab)
            qr_path = self._resolve_qr_path(payload, task_id)
            snapshot = service.snapshot(tab=target_tab)
            if not bool(snapshot.get("logged_in")):
                qr_path = str(service.screenshot_qr(file_name=str(qr_path), tab=target_tab))
            runtime_task = QrcodeRuntimeTask(
                task_id=task_id,
                account_id=str(payload.get("account_id") or "").strip(),
                display_name=str(payload.get("display_name") or "").strip(),
                service=service,
                tab=target_tab,
                qr_image_path=str(qr_path),
            )
            self._tasks[task_id] = runtime_task
            return self._snapshot_response(runtime_task, snapshot=snapshot)
        except Exception as exc:
            service.close()
            return self._envelope(
                False,
                "WECHAT_QRCODE_START_FAILED",
                str(exc),
                task={"task_id": task_id, "status": "error"},
            )

    def poll(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(payload or {})
        task_id = str(payload.get("task_id") or "").strip()
        runtime_task = self._tasks.get(task_id)
        if runtime_task is None:
            return self._envelope(
                False,
                "WECHAT_QRCODE_TASK_NOT_FOUND",
                "QR login task is not active in the plugin.",
                task={"task_id": task_id, "status": "error"},
            )

        try:
            snapshot = runtime_task.service.snapshot(tab=runtime_task.tab)
            return self._snapshot_response(runtime_task, snapshot=snapshot)
        except Exception as exc:
            return self._envelope(
                False,
                "WECHAT_QRCODE_POLL_FAILED",
                str(exc),
                task={"task_id": task_id, "status": "error"},
            )

    def refresh(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(payload or {})
        task_id = str(payload.get("task_id") or "").strip()
        runtime_task = self._tasks.get(task_id)
        if runtime_task is None:
            return self._envelope(
                False,
                "WECHAT_QRCODE_TASK_NOT_FOUND",
                "QR login task is not active in the plugin.",
                task={"task_id": task_id, "status": "error"},
            )

        try:
            runtime_task.service.refresh_qr_code(tab=runtime_task.tab)
            qr_path = runtime_task.service.screenshot_qr(
                file_name=runtime_task.qr_image_path,
                tab=runtime_task.tab,
            )
            runtime_task.qr_image_path = str(qr_path)
            snapshot = runtime_task.service.snapshot(tab=runtime_task.tab)
            return self._snapshot_response(runtime_task, snapshot=snapshot)
        except Exception as exc:
            return self._envelope(
                False,
                "WECHAT_QRCODE_REFRESH_FAILED",
                str(exc),
                task={"task_id": task_id, "status": "error"},
            )

    def cancel(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(payload or {})
        task_id = str(payload.get("task_id") or "").strip()
        runtime_task = self._tasks.pop(task_id, None)
        if runtime_task is not None:
            runtime_task.service.close()
        return self._envelope(
            True,
            "WECHAT_QRCODE_CANCELLED",
            "QR login task was cancelled.",
            result={"status": "cancelled"},
            task={"task_id": task_id, "status": "cancelled"},
        )

    def _snapshot_response(
        self,
        runtime_task: QrcodeRuntimeTask,
        *,
        snapshot: Mapping[str, Any],
    ) -> dict[str, Any]:
        raw_status = str(snapshot.get("status") or "WAIT_SCAN")
        status = self._normalize_status(raw_status)
        status_text = str(snapshot.get("status_text") or status)
        result: dict[str, Any] = {
            "status": status,
            "raw_status": raw_status,
            "status_text": status_text,
            "qr_image_path": runtime_task.qr_image_path,
            "account_id": runtime_task.account_id,
            "display_name": runtime_task.display_name,
        }
        challenge = None

        if status == "logged_in":
            credentials = self._extract_credentials(runtime_task)
            session_summary = self._extract_session_summary(runtime_task, snapshot)
            result.update(
                {
                    "credentials": credentials,
                    "session_summary": session_summary,
                    "display_name": runtime_task.display_name
                    or session_summary.get("display_name")
                    or "WeChat Official Account",
                }
            )
        elif status in {"waiting_scan", "scanned", "expired"}:
            challenge = {
                "type": "qrcode",
                "message": status_text,
                "payload": {
                    "status": status,
                    "qr_image_path": runtime_task.qr_image_path,
                },
            }

        return self._envelope(
            True,
            "WECHAT_QRCODE_STATUS",
            status_text,
            result=result,
            task={
                "task_id": runtime_task.task_id,
                "status": status,
                "status_text": status_text,
                "qr_image_path": runtime_task.qr_image_path,
            },
            challenge=challenge,
        )

    def _extract_credentials(self, runtime_task: QrcodeRuntimeTask) -> dict[str, Any]:
        service = runtime_task.service
        if callable(getattr(service, "extract_credentials", None)):
            credentials = service.extract_credentials(tab=runtime_task.tab)
            if isinstance(credentials, Mapping):
                return dict(credentials)
        return {
            "login_method": "qrcode",
            "logged_in_at": datetime.now(timezone.utc).isoformat(),
        }

    def _extract_session_summary(
        self,
        runtime_task: QrcodeRuntimeTask,
        snapshot: Mapping[str, Any],
    ) -> dict[str, Any]:
        service = runtime_task.service
        if callable(getattr(service, "extract_session_summary", None)):
            summary = service.extract_session_summary(tab=runtime_task.tab)
            if isinstance(summary, Mapping):
                return dict(summary)
        return {
            "login_method": "qrcode",
            "status": "logged_in",
            "login_url": str(snapshot.get("login_url") or ""),
        }

    def _resolve_qr_path(self, payload: Mapping[str, Any], task_id: str) -> Path:
        raw_path = str(payload.get("qr_save_path") or "").strip()
        if raw_path:
            path = Path(raw_path)
        else:
            path = TMP_DIR / f"{task_id}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def _normalize_status(self, raw_status: str) -> str:
        normalized = str(raw_status or "").strip().lower()
        if normalized in {"wait_scan", "waiting", "waiting_scan"}:
            return "waiting_scan"
        if normalized in {"scanned", "confirming"}:
            return "scanned"
        if normalized in {"logged_in", "success"}:
            return "logged_in"
        if normalized == "expired":
            return "expired"
        return "waiting_scan"

    def _envelope(
        self,
        ok: bool,
        code: str,
        message: str,
        *,
        result: Mapping[str, Any] | None = None,
        task: Mapping[str, Any] | None = None,
        challenge: Mapping[str, Any] | None = None,
        errors: list[Mapping[str, Any]] | None = None,
        meta: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "ok": bool(ok),
            "code": code,
            "message": message,
            "result": dict(result or {}),
            "task": dict(task or {}),
            "challenge": dict(challenge) if isinstance(challenge, Mapping) else None,
            "errors": [dict(item) for item in (errors or [])],
            "meta": dict(meta or {}),
        }
