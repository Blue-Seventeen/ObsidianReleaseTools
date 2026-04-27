"""QR code login service for managing async login tasks."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class QrcodeLoginStatus(Enum):
    """QR code login task status."""
    # Browser is being opened
    BROWSER_OPENING = "browser_opening"
    # Waiting for user to scan QR code
    WAITING_SCAN = "waiting_scan"
    # User has scanned, waiting for confirmation
    SCANNED = "scanned"
    # Login successful
    LOGGED_IN = "logged_in"
    # QR code has expired
    EXPIRED = "expired"
    # User cancelled the login
    CANCELLED = "cancelled"
    # Error occurred
    ERROR = "error"


@dataclass
class QrcodeLoginTask:
    """QR code login task data."""
    task_id: str
    plugin_id: str
    account_id: str | None
    display_name: str | None
    status: QrcodeLoginStatus
    status_text: str
    qr_image_path: str | None = None
    qr_expires_at: datetime | None = None
    credentials: dict[str, Any] | None = None
    session_summary: dict[str, Any] | None = None
    error_message: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        """Convert task to dictionary for API response."""
        result = {
            "task_id": self.task_id,
            "plugin_id": self.plugin_id,
            "account_id": self.account_id,
            "status": self.status.value,
            "status_text": self.status_text,
            "qr_image_url": f"/api/accounts/qrcode-login/qr/{self.task_id}" if self.qr_image_path else None,
            "expires_at": self.qr_expires_at.isoformat() if self.qr_expires_at else None,
            "progress_percent": self._get_progress_percent(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

        if self.status == QrcodeLoginStatus.LOGGED_IN and self.account_id:
            result["account"] = {
                "account_id": self.account_id,
                "display_name": self.display_name,
            }

        if self.error_message:
            result["error_message"] = self.error_message

        return result

    def _get_progress_percent(self) -> int:
        """Get progress percentage based on status."""
        status_progress = {
            QrcodeLoginStatus.BROWSER_OPENING: 10,
            QrcodeLoginStatus.WAITING_SCAN: 30,
            QrcodeLoginStatus.SCANNED: 60,
            QrcodeLoginStatus.LOGGED_IN: 100,
            QrcodeLoginStatus.EXPIRED: 0,
            QrcodeLoginStatus.CANCELLED: 0,
            QrcodeLoginStatus.ERROR: 0,
        }
        return status_progress.get(self.status, 0)


class QrcodeLoginService:
    """Singleton service for managing QR code login tasks."""

    _instance = None
    _lock = threading.RLock()

    # QR code validity period (seconds)
    QR_CODE_TIMEOUT_SECONDS = 300  # 5 minutes

    def __new__(cls) -> "QrcodeLoginService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, '_initialized', False):
            return
        self._tasks: dict[str, QrcodeLoginTask] = {}
        self._tasks_lock = threading.RLock()
        self._initialized = True

    def create_task(
        self,
        plugin_id: str,
        account_id: str | None = None,
        display_name: str | None = None,
    ) -> QrcodeLoginTask:
        """Create a new QR code login task."""
        task_id = f"qrl_{uuid.uuid4().hex[:12]}"
        task = QrcodeLoginTask(
            task_id=task_id,
            plugin_id=plugin_id,
            account_id=account_id,
            display_name=display_name,
            status=QrcodeLoginStatus.BROWSER_OPENING,
            status_text="正在初始化扫码登录流程...",
        )

        with self._tasks_lock:
            self._tasks[task_id] = task

        return task

    def get_task(self, task_id: str) -> QrcodeLoginTask | None:
        """Get task by ID."""
        with self._tasks_lock:
            return self._tasks.get(task_id)

    def update_task(
        self,
        task_id: str,
        status: QrcodeLoginStatus | None = None,
        status_text: str | None = None,
        qr_image_path: str | None = None,
        qr_expires_at: datetime | None = None,
        credentials: dict[str, Any] | None = None,
        session_summary: dict[str, Any] | None = None,
        error_message: str | None = None,
        account_id: str | None = None,
        display_name: str | None = None,
    ) -> bool:
        """Update task status and data."""
        with self._tasks_lock:
            task = self._tasks.get(task_id)
            if task is None:
                return False

            if status is not None:
                task.status = status
            if status_text is not None:
                task.status_text = status_text
            if qr_image_path is not None:
                task.qr_image_path = qr_image_path
            if qr_expires_at is not None:
                task.qr_expires_at = qr_expires_at
            if credentials is not None:
                task.credentials = credentials
            if session_summary is not None:
                task.session_summary = session_summary
            if error_message is not None:
                task.error_message = error_message
            if account_id is not None:
                task.account_id = account_id
            if display_name is not None:
                task.display_name = display_name

            task.updated_at = datetime.now(timezone.utc)
            return True

    def cancel_task(self, task_id: str) -> bool:
        """Cancel a task."""
        return self.update_task(
            task_id,
            status=QrcodeLoginStatus.CANCELLED,
            status_text="用户已取消扫码登录",
        )

    def delete_task(self, task_id: str) -> bool:
        """Delete a task."""
        with self._tasks_lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                return True
            return False

    def cleanup_expired_tasks(self, max_age_seconds: int = 3600) -> int:
        """Clean up expired tasks."""
        now = datetime.now(timezone.utc)
        with self._tasks_lock:
            expired_ids = [
                task_id
                for task_id, task in self._tasks.items()
                if (now - task.updated_at).total_seconds() > max_age_seconds
                or task.status in (QrcodeLoginStatus.CANCELLED, QrcodeLoginStatus.ERROR)
            ]
            for task_id in expired_ids:
                del self._tasks[task_id]
            return len(expired_ids)

    def list_active_tasks(self) -> list[QrcodeLoginTask]:
        """List all active tasks."""
        with self._tasks_lock:
            return [
                task for task in self._tasks.values()
                if task.status not in (QrcodeLoginStatus.CANCELLED, QrcodeLoginStatus.ERROR, QrcodeLoginStatus.LOGGED_IN)
            ]


# Global instance
_qrcode_login_service: QrcodeLoginService | None = None


def get_qrcode_login_service() -> QrcodeLoginService:
    """Get the global QR code login service instance."""
    global _qrcode_login_service
    if _qrcode_login_service is None:
        _qrcode_login_service = QrcodeLoginService()
    return _qrcode_login_service
