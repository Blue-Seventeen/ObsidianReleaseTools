"""Account connection test service.

This service tests account connections by:
1. Loading credentials from encrypted database
2. Creating a clean browser instance
3. Injecting cookies into the browser
4. Navigating to the platform
5. Verifying login status
"""

from __future__ import annotations

import logging
import tempfile
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

# Test timeout in seconds
TEST_TIMEOUT = 60


@dataclass
class TestConnectionTask:
    """Represents a test connection task."""
    task_id: str
    plugin_id: str
    account_id: str
    status: str = "pending"  # pending, running, success, failed
    status_text: str = "正在初始化..."
    error_message: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None


class AccountTestService:
    """Service for testing account connections.

    Tests connection by injecting credentials into a browser
    and verifying the login status on the target platform.
    """

    _instance = None
    _lock = threading.RLock()

    def __new__(cls) -> "AccountTestService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, '_initialized', False):
            return
        self._tasks: dict[str, TestConnectionTask] = {}
        self._tasks_lock = threading.RLock()
        self._initialized = True

    def create_task(self, plugin_id: str, account_id: str) -> TestConnectionTask:
        """Create a new test connection task."""
        task_id = f"test_{uuid4().hex[:8]}"
        task = TestConnectionTask(
            task_id=task_id,
            plugin_id=plugin_id,
            account_id=account_id,
        )
        with self._tasks_lock:
            self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> TestConnectionTask | None:
        """Get task by ID."""
        with self._tasks_lock:
            return self._tasks.get(task_id)

    def update_task(self, task_id: str, **kwargs) -> None:
        """Update task fields."""
        with self._tasks_lock:
            task = self._tasks.get(task_id)
            if task:
                for key, value in kwargs.items():
                    if hasattr(task, key):
                        setattr(task, key, value)

    def run_test(self, task_id: str, plugin_manager: Any, account_service: Any) -> None:
        """Run the connection test in a background thread."""
        task = self.get_task(task_id)
        if not task:
            return

        try:
            self._execute_test(task, plugin_manager, account_service)
        except Exception as e:
            logger.exception(f"Test connection task {task_id} failed")
            self.update_task(
                task_id,
                status="failed",
                error_message=str(e),
                completed_at=datetime.now(timezone.utc),
            )

    def _execute_test(
        self,
        task: TestConnectionTask,
        plugin_manager: Any,
        account_service: Any,
    ) -> None:
        """Execute the connection test.

        Flow:
        1. Load account credentials from encrypted database
        2. Get plugin instance
        3. Create clean browser instance
        4. Navigate to login URL
        5. Inject cookies into browser
        6. Verify login status
        7. Close browser
        """
        from src.main.infra.browser_manager import get_browser_manager

        self.update_task(task.task_id, status="running", status_text="正在加载凭证...")

        # Step 1: Load account with credentials
        account = account_service.get_account(task.plugin_id, task.account_id)
        if not account:
            self.update_task(
                task.task_id,
                status="failed",
                error_message="账号不存在",
                completed_at=datetime.now(timezone.utc),
            )
            return

        credentials = account.get("credentials", {})
        cookie = credentials.get("cookie", {})

        if not cookie:
            self.update_task(
                task.task_id,
                status="failed",
                error_message="账号没有保存登录凭证",
                completed_at=datetime.now(timezone.utc),
            )
            return

        # Step 2: Get plugin instance
        self.update_task(task.task_id, status_text="正在获取插件实例...")
        plugin = plugin_manager.get_plugin(task.plugin_id)
        if not plugin:
            self.update_task(
                task.task_id,
                status="failed",
                error_message=f"插件未找到: {task.plugin_id}",
                completed_at=datetime.now(timezone.utc),
            )
            return

        # Step 3: Create clean browser instance
        self.update_task(task.task_id, status_text="正在启动浏览器...")
        browser_manager = get_browser_manager()

        try:
            session = browser_manager.acquire_session(
                headless=False,  # Show browser for user to see
                clean_session=True,  # Use temp profile
                timeout=30,
            )
        except Exception as e:
            self.update_task(
                task.task_id,
                status="failed",
                error_message=f"无法启动浏览器: {e}",
                completed_at=datetime.now(timezone.utc),
            )
            return

        try:
            # Get login URL from plugin
            login_url = self._get_login_url(plugin)
            if not login_url:
                self.update_task(
                    task.task_id,
                    status="failed",
                    error_message="无法获取登录地址",
                    completed_at=datetime.now(timezone.utc),
                )
                return

            # Step 4: Navigate to login URL
            self.update_task(task.task_id, status_text="正在访问目标平台...")
            tab = session.get_or_create_tab(task.task_id)
            tab.get(login_url)
            time.sleep(1)  # Wait for page to load

            # Step 5: Inject cookies
            self.update_task(task.task_id, status_text="正在注入凭证...")
            self._inject_cookies(tab, cookie, login_url)

            # Refresh page to apply cookies
            tab.refresh()
            time.sleep(2)  # Wait for page to reload

            # Step 6: Verify login status
            self.update_task(task.task_id, status_text="正在验证登录状态...")
            is_logged_in = self._check_login_status(plugin, tab)

            if is_logged_in:
                self.update_task(
                    task.task_id,
                    status="success",
                    status_text="连接测试成功，登录状态有效",
                    completed_at=datetime.now(timezone.utc),
                )
            else:
                self.update_task(
                    task.task_id,
                    status="failed",
                    error_message="登录状态已失效，请重新登录",
                    completed_at=datetime.now(timezone.utc),
                )

        finally:
            # Step 7: Close browser
            browser_manager.release_session(session.session_id, close=True)

    def _get_login_url(self, plugin: Any) -> str | None:
        """Get login URL from plugin."""
        # Try to get from plugin settings
        if hasattr(plugin, 'settings') and hasattr(plugin.settings, 'login_url'):
            return plugin.settings.login_url

        # Try to get from plugin capabilities
        if hasattr(plugin, 'get_capabilities'):
            caps = plugin.get_capabilities()
            if caps.get('login_url'):
                return caps['login_url']

        # Fallback based on plugin ID
        if 'weixin' in plugin.metadata.plugin_id:
            return "https://mp.weixin.qq.com/"

        return None

    def _inject_cookies(self, tab: Any, cookies: dict[str, Any], url: str) -> None:
        """Inject cookies into browser tab.

        Args:
            tab: Browser tab instance
            cookies: Dictionary of cookie name -> value
            url: Base URL for cookies
        """
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc

            # Convert cookie dict to DrissionPage format
            cookie_list = []
            for name, value in cookies.items():
                if isinstance(value, dict):
                    # Already in detailed format - ensure it has required fields
                    cookie_item = dict(value)
                    if 'name' not in cookie_item:
                        cookie_item['name'] = name
                    if 'value' not in cookie_item:
                        cookie_item['value'] = str(value.get('value', ''))
                    cookie_list.append(cookie_item)
                else:
                    # Simple name-value format - convert to DrissionPage format
                    cookie_list.append({
                        'name': name,
                        'value': str(value),
                        'domain': domain,
                        'path': '/',
                    })

            # Use tab.set.cookies() to set cookies
            if hasattr(tab, 'set') and hasattr(tab.set, 'cookies'):
                tab.set.cookies(cookie_list)
                logger.info(f"Injected {len(cookie_list)} cookies for {domain}")
            else:
                # Fallback to JavaScript injection
                logger.warning("tab.set.cookies not available, using JavaScript fallback")
                self._inject_cookies_via_js(tab, cookies)

        except Exception as e:
            logger.warning(f"Failed to inject cookies: {e}")
            # Try alternative method
            try:
                self._inject_cookies_via_js(tab, cookies)
            except Exception as e2:
                logger.error(f"Alternative cookie injection also failed: {e2}")

    def _inject_cookies_via_js(self, tab: Any, cookies: dict[str, Any]) -> None:
        """Inject cookies using JavaScript as fallback."""
        js_code = ""
        for name, value in cookies.items():
            # Escape special characters
            value_str = str(value).replace("\\", "\\\\").replace("'", "\\'")
            js_code += f"document.cookie = '{name}={value_str}; path=/';\n"

        if js_code and hasattr(tab, 'run_js'):
            tab.run_js(js_code)
            logger.info("Injected cookies via JavaScript")

    def _check_login_status(self, plugin: Any, tab: Any) -> bool:
        """Check if the user is logged in on the platform.

        Args:
            plugin: Plugin instance
            tab: Browser tab

        Returns:
            True if logged in, False otherwise
        """
        try:
            # Try plugin's is_logged_in method
            if hasattr(plugin, 'create_login_service'):
                login_service = plugin.create_login_service()
                if hasattr(login_service, 'is_logged_in'):
                    return login_service.is_logged_in(tab=tab)

            # Fallback: check URL for success indicators
            current_url = tab.url or ""
            success_keywords = ['cgi-bin/home', 'cgi-bin/frame', 'home', 'dashboard']

            for keyword in success_keywords:
                if keyword in current_url:
                    return True

            return False

        except Exception as e:
            logger.warning(f"Failed to check login status: {e}")
            return False

    def cleanup_old_tasks(self, max_age_seconds: int = 300) -> int:
        """Remove old completed tasks."""
        count = 0
        cutoff = datetime.now(timezone.utc).timestamp() - max_age_seconds

        with self._tasks_lock:
            to_remove = []
            for task_id, task in self._tasks.items():
                if task.completed_at and task.completed_at.timestamp() < cutoff:
                    to_remove.append(task_id)

            for task_id in to_remove:
                del self._tasks[task_id]
                count += 1

        return count


# Global instance
_test_service: AccountTestService | None = None


def get_account_test_service() -> AccountTestService:
    """Get the global account test service instance."""
    global _test_service
    if _test_service is None:
        _test_service = AccountTestService()
    return _test_service
