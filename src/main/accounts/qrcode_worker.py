"""QR code login worker for executing browser-based login in background threads.

Architecture:
    - Platform side: Creates and manages browser instances (with max limit)
    - Platform side: Allocates tabs for each login task
    - Plugin side: Receives browser/tab, navigates to login URL, captures QR, detects status
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from src.main.accounts.qrcode_login_service import (
    QrcodeLoginService,
    QrcodeLoginStatus,
    QrcodeLoginTask,
)
from src.main.infra.browser_manager import BrowserSession, get_browser_manager

logger = logging.getLogger(__name__)

# Status polling interval (seconds)
POLL_INTERVAL = 1.0

# Total timeout for login flow (seconds)
LOGIN_TIMEOUT = 600  # 10 minutes

# Timeout for acquiring browser slot (seconds)
ACQUIRE_TIMEOUT = 120  # 2 minutes


class QrcodeLoginWorker:
    """Worker for executing QR code login flow in background thread.

    The platform side manages the browser lifecycle (with max concurrent limit),
    while plugins handle platform-specific login logic within their assigned browser tab.
    """

    def __init__(
        self,
        plugin_manager: Any,
        account_service: Any,
        qrcode_service: QrcodeLoginService | None = None,
        browser_manager: Any = None,
    ) -> None:
        self._plugin_manager = plugin_manager
        self._account_service = account_service
        self._qrcode_service = qrcode_service or QrcodeLoginService()
        self._browser_manager = browser_manager or get_browser_manager()
        self._threads: dict[str, threading.Thread] = {}
        self._threads_lock = threading.RLock()
        self._stop_flags: dict[str, bool] = {}
        # Track browser sessions per task (for cleanup): task_id -> session_id
        self._task_sessions: dict[str, str] = {}

    def start_task(self, task_id: str) -> bool:
        """Start a background thread for the login task."""
        with self._threads_lock:
            if task_id in self._threads:
                return False  # Task already running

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
        """Check if a task is currently running."""
        with self._threads_lock:
            return task_id in self._threads and self._threads[task_id].is_alive()

    def _should_stop(self, task_id: str) -> bool:
        """Check if task should stop."""
        with self._threads_lock:
            return self._stop_flags.get(task_id, False)

    def _run_login_flow(self, task_id: str) -> None:
        """Execute login flow in background thread."""
        try:
            self._execute_login_flow(task_id)
        except Exception as e:
            logger.exception(f"QR code login task {task_id} failed")
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=str(e),
            )
        finally:
            with self._threads_lock:
                self._threads.pop(task_id, None)
                self._stop_flags.pop(task_id, None)
            # Clean up browser session if needed
            self._cleanup_browser_session(task_id)

    def _execute_login_flow(self, task_id: str) -> None:
        """Execute the core login flow.

        Flow:
            1. Platform: Acquire browser session (wait if limit reached)
            2. Platform: Get or create tab for this task
            3. Platform: Get plugin login service
            4. Plugin: Navigate to login URL (in the assigned tab)
            5. Plugin: Capture QR code screenshot
            6. Plugin: Poll login status
            7. Platform: Save credentials on success
            8. Platform: Release browser session (allow other tasks)
        """
        task = self._qrcode_service.get_task(task_id)
        if task is None:
            logger.warning(f"Task {task_id} not found")
            return

        # Get plugin instance
        plugin = self._get_plugin(task.plugin_id)
        if plugin is None:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"插件未找到: {task.plugin_id}",
            )
            return

        # Check if plugin supports QR code login
        if not self._plugin_supports_qrcode(plugin):
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message="该插件不支持扫码登录",
            )
            return

        # ========== PLATFORM SIDE: Browser Management ==========

        # Step 1: Update status - waiting for browser slot
        active_count = self._browser_manager.get_active_count()
        max_sessions = self._browser_manager.get_max_sessions()
        if active_count >= max_sessions:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.BROWSER_OPENING,
                status_text=f"等待浏览器槽位释放（当前活跃: {active_count}/{max_sessions}）...",
            )

        # Step 2: Acquire browser session (PLATFORM SIDE - with limit)
        # This will wait if max concurrent browsers reached
        # Use clean_session=True because:
        # 1. Cookies are stored in database (not browser profile)
        # 2. Each login should start fresh
        # 3. Profile will be destroyed after task completes
        session = None
        try:
            session = self._browser_manager.acquire_session(
                account_id=task.account_id,
                headless=False,
                clean_session=True,  # Use temporary profile, don't persist
                timeout=ACQUIRE_TIMEOUT,
            )
            self._task_sessions[task_id] = session.session_id
            logger.info(f"Task {task_id} acquired browser session {session.session_id}")
        except TimeoutError as e:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"获取浏览器槽位超时: {e}",
            )
            return
        except Exception as e:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"无法创建浏览器会话: {e}",
            )
            return

        # Step 3: Update status - browser opened
        self._qrcode_service.update_task(
            task_id,
            status=QrcodeLoginStatus.BROWSER_OPENING,
            status_text="浏览器已启动，正在准备登录页面...",
        )

        # Step 3: Create a tab for this task (PLATFORM SIDE)
        try:
            tab = session.get_or_create_tab(task_id)
        except Exception as e:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"无法创建浏览器标签页: {e}",
            )
            return

        # ========== PLUGIN SIDE: Login Operations ==========

        # Step 4: Create login service (plugin is responsible for initialization)
        try:
            # Plugin receives browser and tab from platform
            login_service = plugin.create_login_service(
                browser=session.browser,
                tab=tab,
            )
        except TypeError:
            # Plugin doesn't support browser/tab injection, try legacy method
            try:
                login_service = plugin.create_login_service()
            except Exception as e:
                self._qrcode_service.update_task(
                    task_id,
                    status=QrcodeLoginStatus.ERROR,
                    error_message=f"无法创建登录服务: {e}",
                )
                return
        except Exception as e:
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"无法创建登录服务: {e}",
            )
            return

        try:
            # Step 5: Navigate to login URL (PLUGIN SIDE)
            try:
                if hasattr(login_service, 'navigate_to_login'):
                    login_service.navigate_to_login(tab=tab)
                elif hasattr(login_service, 'ensure_session'):
                    login_service.ensure_session(tab=tab)
                # Wait for page to load
                time.sleep(1)
            except Exception as e:
                logger.warning(f"Navigation warning: {e}")

            # Step 6: Update status - waiting for scan
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.WAITING_SCAN,
                status_text="等待扫码，请在手机上确认登录",
            )

            # Step 7: Capture QR code (PLUGIN SIDE)
            qr_path = self._capture_qr_code(login_service, tab, task_id)
            if qr_path:
                expires_at = datetime.now(timezone.utc) + timedelta(
                    seconds=QrcodeLoginService.QR_CODE_TIMEOUT_SECONDS
                )
                self._qrcode_service.update_task(
                    task_id,
                    qr_image_path=str(qr_path),
                    qr_expires_at=expires_at,
                )

            # Step 8: Poll login status (PLUGIN SIDE detects, PLATFORM SIDE manages)
            start_time = time.time()
            last_status = None
            has_seen_qr = False  # Track if we've seen a QR code

            while True:
                # Check timeout
                if time.time() - start_time > LOGIN_TIMEOUT:
                    self._qrcode_service.update_task(
                        task_id,
                        status=QrcodeLoginStatus.ERROR,
                        error_message="扫码登录超时，请重试",
                    )
                    break

                # Check if should stop
                if self._should_stop(task_id):
                    self._qrcode_service.update_task(
                        task_id,
                        status=QrcodeLoginStatus.CANCELLED,
                        status_text="用户已取消",
                    )
                    break

                # Check current task status (may be cancelled externally)
                current_task = self._qrcode_service.get_task(task_id)
                if current_task and current_task.status == QrcodeLoginStatus.CANCELLED:
                    break

                # Detect login status (PLUGIN SIDE)
                try:
                    status_info = self._detect_login_status(login_service, tab)
                    current_status = status_info.get("status")

                    if current_status != last_status:
                        last_status = current_status
                        logger.info(f"Task {task_id} status: {current_status}")

                    if current_status == "LOGGED_IN":
                        # Only accept LOGGED_IN if we've seen a QR code (user actually scanned)
                        # This prevents false positives from server-side session persistence
                        if has_seen_qr:
                            # Login successful - PLATFORM SIDE saves credentials
                            self._qrcode_service.update_task(
                                task_id,
                                status=QrcodeLoginStatus.LOGGED_IN,
                                status_text="登录成功，正在保存凭证...",
                            )
                            self._handle_login_success(task_id, login_service, tab)
                        else:
                            # False positive - already logged in on server but no QR scanned
                            logger.warning(f"Task {task_id}: Detected LOGGED_IN but no QR code seen - session may be stale")
                            # Continue polling to see if we can get a QR code
                            if not task.qr_image_path:
                                qr_path = self._capture_qr_code(login_service, tab, task_id)
                                if qr_path:
                                    has_seen_qr = True
                                    expires_at = datetime.now(timezone.utc) + timedelta(
                                        seconds=QrcodeLoginService.QR_CODE_TIMEOUT_SECONDS
                                    )
                                    self._qrcode_service.update_task(
                                        task_id,
                                        status=QrcodeLoginStatus.WAITING_SCAN,
                                        status_text="请扫描二维码登录",
                                        qr_image_path=str(qr_path),
                                        qr_expires_at=expires_at,
                                    )
                        break

                    elif current_status == "SCANNED":
                        has_seen_qr = True  # User scanned, so QR was shown
                        self._qrcode_service.update_task(
                            task_id,
                            status=QrcodeLoginStatus.SCANNED,
                            status_text="已扫码，请在手机上确认登录",
                        )

                    elif current_status == "EXPIRED":
                        self._refresh_qr_code(task_id, login_service, tab)

                    elif current_status == "WAIT_SCAN":
                        # Try to capture QR code if not yet captured
                        if not has_seen_qr:
                            qr_path = self._capture_qr_code(login_service, tab, task_id)
                            if qr_path:
                                has_seen_qr = True
                                expires_at = datetime.now(timezone.utc) + timedelta(
                                    seconds=QrcodeLoginService.QR_CODE_TIMEOUT_SECONDS
                                )
                                self._qrcode_service.update_task(
                                    task_id,
                                    status=QrcodeLoginStatus.WAITING_SCAN,
                                    status_text="请扫描二维码登录",
                                    qr_image_path=str(qr_path),
                                    qr_expires_at=expires_at,
                                )

                except Exception as e:
                    logger.warning(f"Error detecting login status: {e}")

                # Wait for next poll
                time.sleep(POLL_INTERVAL)

        finally:
            # Browser cleanup is handled in _cleanup_browser_session
            # (called from _run_login_flow's finally block)
            pass

    def _get_plugin(self, plugin_id: str) -> Any:
        """Get plugin instance by ID."""
        try:
            return self._plugin_manager.get_plugin(plugin_id)
        except Exception as e:
            logger.error(f"Failed to get plugin {plugin_id}: {e}")
            return None

    def _plugin_supports_qrcode(self, plugin: Any) -> bool:
        """Check if plugin supports QR code login."""
        try:
            capabilities = plugin.get_capabilities()
            challenge_types = capabilities.get("challenge_types", [])
            return "qrcode" in challenge_types
        except Exception:
            return False

    def _capture_qr_code(self, login_service: Any, tab: Any, task_id: str) -> Path | None:
        """Capture QR code screenshot (PLUGIN SIDE)."""
        try:
            # Create temp directory for QR images
            from src.main.config.schema import get_resource_root
            qr_dir = get_resource_root() / "tmp" / "qrcode"
            qr_dir.mkdir(parents=True, exist_ok=True)

            qr_path = qr_dir / f"{task_id}.png"

            # Try plugin method first
            if hasattr(login_service, 'capture_qr_code'):
                login_service.capture_qr_code(tab=tab, save_path=str(qr_path))
                return qr_path

            # Try screenshot_qr method
            if hasattr(login_service, 'screenshot_qr'):
                login_service.screenshot_qr(tab=tab, file_name=str(qr_path))
                return qr_path

            # Fallback: screenshot the whole tab
            if hasattr(tab, 'get_screenshot'):
                tab.get_screenshot(path=str(qr_path))
                return qr_path

            return None
        except Exception as e:
            logger.warning(f"Failed to capture QR code: {e}")
            return None

    def _detect_login_status(self, login_service: Any, tab: Any) -> dict[str, Any]:
        """Detect current login status (PLUGIN SIDE)."""
        try:
            # Try detect_status method (returns tuple: status, status_text)
            if hasattr(login_service, 'detect_status'):
                result = login_service.detect_status(tab=tab)
                if isinstance(result, tuple) and len(result) >= 1:
                    status = result[0]
                    status_text = result[1] if len(result) > 1 else ""
                    return {"status": status, "status_text": status_text}
                elif isinstance(result, dict):
                    return result

            # Try is_logged_in method (plugin-specific URL check)
            if hasattr(login_service, 'is_logged_in'):
                if login_service.is_logged_in(tab=tab):
                    return {"status": "LOGGED_IN"}

            # Try snapshot method
            if hasattr(login_service, 'snapshot'):
                snapshot = login_service.snapshot(tab=tab)
                logged_in = snapshot.get("logged_in", False)
                if logged_in:
                    return {"status": "LOGGED_IN"}
                status = snapshot.get("status", "")
                if status:
                    return {"status": status, "status_text": snapshot.get("status_text", "")}

            return {"status": "WAITING"}

        except Exception as e:
            logger.warning(f"Error detecting status: {e}")
            return {"status": "UNKNOWN"}

    def _refresh_qr_code(self, task_id: str, login_service: Any, tab: Any) -> None:
        """Refresh QR code (PLUGIN SIDE)."""
        try:
            if hasattr(login_service, 'refresh_qr_code'):
                login_service.refresh_qr_code(tab=tab)

                qr_path = self._capture_qr_code(login_service, tab, task_id)
                if qr_path:
                    expires_at = datetime.now(timezone.utc) + timedelta(
                        seconds=QrcodeLoginService.QR_CODE_TIMEOUT_SECONDS
                    )
                    self._qrcode_service.update_task(
                        task_id,
                        status=QrcodeLoginStatus.WAITING_SCAN,
                        status_text="二维码已刷新，请重新扫码",
                        qr_image_path=str(qr_path),
                        qr_expires_at=expires_at,
                    )
        except Exception as e:
            logger.warning(f"Failed to refresh QR code: {e}")

    def _handle_login_success(self, task_id: str, login_service: Any, tab: Any) -> None:
        """Handle successful login - PLATFORM SIDE saves credentials."""
        task = self._qrcode_service.get_task(task_id)
        if task is None:
            return

        try:
            # Extract credentials (PLUGIN SIDE may provide)
            credentials = self._extract_credentials(login_service, tab)
            session_summary = self._extract_session_summary(login_service, tab)

            # Generate account ID if not provided
            account_id = task.account_id
            if not account_id:
                account_id = f"acct_{uuid.uuid4().hex[:12]}"

            # Get display name
            display_name = task.display_name
            if hasattr(login_service, 'snapshot'):
                snapshot = login_service.snapshot(tab=tab)
                if not display_name and snapshot.get("user_info"):
                    display_name = snapshot["user_info"].get("nickname", "")

            # Save account (PLATFORM SIDE)
            self._account_service.upsert_account(
                plugin_id=task.plugin_id,
                account_id=account_id,
                display_name=display_name or "新账号",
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
                status_text="登录成功，账号已保存",
            )

            logger.info(f"Account {account_id} saved for task {task_id}")

        except Exception as e:
            logger.exception(f"Failed to save account for task {task_id}")
            self._qrcode_service.update_task(
                task_id,
                status=QrcodeLoginStatus.ERROR,
                error_message=f"保存账号失败: {e}",
            )

    def _extract_credentials(self, login_service: Any, tab: Any) -> dict[str, Any]:
        """Extract credentials from login service."""
        credentials = {
            "login_method": "qrcode",
            "logged_in_at": datetime.now(timezone.utc).isoformat(),
        }

        try:
            # Plugin may provide extract_credentials method
            if hasattr(login_service, 'extract_credentials'):
                plugin_credentials = login_service.extract_credentials(tab=tab)
                if plugin_credentials:
                    credentials.update(plugin_credentials)
            else:
                # Fallback: get cookies from tab
                if hasattr(tab, 'cookies'):
                    cookies = tab.cookies()
                    if cookies:
                        if isinstance(cookies, dict):
                            credentials["cookie"] = cookies
                        elif isinstance(cookies, list):
                            credentials["cookie"] = {c.get("name", ""): c.get("value", "") for c in cookies}
        except Exception as e:
            logger.warning(f"Failed to extract credentials: {e}")

        return credentials

    def _extract_session_summary(self, login_service: Any, tab: Any) -> dict[str, Any]:
        """Extract session summary from login service."""
        summary = {
            "login_method": "qrcode",
            "status": "logged_in",
        }

        try:
            if hasattr(login_service, 'snapshot'):
                snapshot = login_service.snapshot(tab=tab)
                summary.update({
                    "user_info": snapshot.get("user_info", {}),
                    "login_url": snapshot.get("login_url", ""),
                })
        except Exception as e:
            logger.warning(f"Failed to extract session summary: {e}")

        return summary

    def _close_tab(self, session: BrowserSession, task_id: str) -> None:
        """Close the tab for a task."""
        try:
            session.close_tab(task_id)
        except Exception as e:
            logger.warning(f"Failed to close tab for task {task_id}: {e}")

    def _cleanup_browser_session(self, task_id: str) -> None:
        """Release browser session slot after task completes.

        For QR login tasks, we close the browser after completion because:
        1. Login is a one-time operation
        2. We need to release the slot for other waiting tasks
        3. The account profile is preserved (cookies saved in profile directory)
        """
        session_id = self._task_sessions.pop(task_id, None)
        if session_id:
            try:
                # Close browser and release slot
                self._browser_manager.release_session(session_id, close=True)
                logger.info(f"Released browser session {session_id} for task {task_id}")
            except Exception as e:
                logger.warning(f"Failed to release browser session for task {task_id}: {e}")