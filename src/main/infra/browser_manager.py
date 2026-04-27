"""Browser manager service for managing browser instances with account isolation.

Deprecated:
    New platform flows must use src.main.browser.BrowserService. This module is
    kept only for legacy compatibility until remaining old callers are migrated.

Features:
- Account-isolated browser profiles (each account has its own cookie storage)
- Maximum concurrent browser limit based on system memory
- Session queue when limit is reached
- Clean session option for one-time use
"""

from __future__ import annotations

import logging
import shutil
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

# Default maximum concurrent browsers
DEFAULT_MAX_SESSIONS = 3

# Minimum memory (MB) required per browser instance
MEMORY_PER_BROWSER_MB = 400


@dataclass
class BrowserSession:
    """Represents a browser session with its tabs."""
    session_id: str
    browser: Any
    account_id: str | None = None  # Associated account ID
    profile_path: Path | None = None  # Profile directory path
    _tmp_profile_dir: str | None = None  # Temporary profile dir to cleanup
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    tabs: dict[str, Any] = field(default_factory=dict)  # task_id -> tab
    _lock: threading.RLock = field(default_factory=threading.RLock)

    def create_tab(self, url: str = "") -> Any:
        """Create a new tab in this browser."""
        with self._lock:
            tab = self.browser.new_tab(url=url)
            return tab

    def get_or_create_tab(self, task_id: str, url: str = "") -> Any:
        """Get existing tab or create a new one for a task."""
        with self._lock:
            if task_id in self.tabs:
                return self.tabs[task_id]
            tab = self.create_tab(url)
            self.tabs[task_id] = tab
            return tab

    def close_tab(self, task_id: str) -> None:
        """Close a specific tab."""
        with self._lock:
            if task_id in self.tabs:
                try:
                    self.tabs[task_id].close()
                except Exception:
                    pass
                del self.tabs[task_id]

    def close(self) -> None:
        """Close the browser and all tabs, clean up temporary profile if any."""
        try:
            if self.browser:
                self.browser.quit()
        except Exception as e:
            logger.warning(f"Failed to close browser: {e}")
        finally:
            self.browser = None
            self.tabs.clear()

        # Clean up temporary profile directory if created
        if self._tmp_profile_dir:
            try:
                import shutil
                shutil.rmtree(self._tmp_profile_dir, ignore_errors=True)
                logger.debug(f"Cleaned up temp profile: {self._tmp_profile_dir}")
            except Exception as e:
                logger.warning(f"Failed to clean up temp profile: {e}")
            finally:
                self._tmp_profile_dir = None


class BrowserManager:
    """Singleton manager for browser instances.

    This service manages browser lifecycle with support for:
    - Account-isolated profiles (each account has independent cookies)
    - Maximum concurrent browser limit
    - Automatic memory-based limit detection
    - Session queue when limit is reached
    """

    _instance = None
    _lock = threading.RLock()

    def __new__(cls) -> "BrowserManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, max_sessions: int | None = None) -> None:
        if getattr(self, '_initialized', False):
            return

        # Maximum concurrent browser sessions
        self._max_sessions = max_sessions or self._detect_max_sessions()

        # Active sessions: session_id -> BrowserSession
        self._sessions: dict[str, BrowserSession] = {}
        self._sessions_lock = threading.RLock()

        # Account to session mapping: account_id -> session_id
        self._account_sessions: dict[str, str] = {}

        # Profile directory for account-isolated browsers
        self._profiles_dir = self._get_profiles_dir()
        self._profiles_dir.mkdir(parents=True, exist_ok=True)

        # Session available semaphore for queue management
        self._session_semaphore = threading.Semaphore(self._max_sessions)

        # Condition for waiting when limit reached
        self._session_available = threading.Condition(self._sessions_lock)

        self._initialized = True
        logger.info(f"BrowserManager initialized with max_sessions={self._max_sessions}")

    def _get_profiles_dir(self) -> Path:
        """Get the directory for storing browser profiles."""
        try:
            from src.main.config.schema import get_resource_root
            return get_resource_root() / "browser_profiles"
        except Exception:
            return Path("res/browser_profiles")

    def _detect_max_sessions(self) -> int:
        """Detect maximum concurrent browser sessions based on system memory."""
        try:
            import psutil
            total_mb = psutil.virtual_memory().total / (1024 * 1024)
            available_mb = psutil.virtual_memory().available / (1024 * 1024)

            # Calculate based on available memory, leave some buffer
            usable_mb = min(total_mb * 0.5, available_mb * 0.7)
            max_by_memory = int(usable_mb / MEMORY_PER_BROWSER_MB)

            # Clamp to reasonable range
            result = max(1, min(max_by_memory, 8))

            logger.info(f"Detected max sessions: {result} (total: {total_mb:.0f}MB, available: {available_mb:.0f}MB)")
            return result
        except Exception as e:
            logger.warning(f"Failed to detect memory, using default: {e}")
            return DEFAULT_MAX_SESSIONS

    def _import_drissionpage(self) -> tuple[Any, Any]:
        """Import DrissionPage."""
        try:
            from DrissionPage import Chromium, ChromiumOptions
            from DrissionPage.common import Settings
            Settings.set_language("zh_cn")
            return Chromium, ChromiumOptions
        except ImportError as e:
            raise RuntimeError(
                "DrissionPage not installed. Install with: pip install DrissionPage"
            ) from e

    def _resolve_browser_path(self) -> str:
        """Resolve browser executable path from settings."""
        # Try to get from app config
        try:
            from src.main.config.service import ConfigService
            config_service = ConfigService()
            global_config = config_service.get_global_config()
            browser_path = global_config.get("default_browser_path", "")
            if browser_path and Path(browser_path).exists():
                return browser_path
        except Exception:
            pass

        # Try portable browser candidates
        candidates = [
            Path("lib/GoogleChromePortable@142.0.7444.135/GoogleChromePortable.exe"),
            Path("plugins/plugin-mp.weixin.qq.com/lib/GoogleChromePortable@142.0.7444.135/GoogleChromePortable.exe"),
        ]
        for candidate in candidates:
            if candidate.exists():
                return str(candidate)

        return ""

    def _get_profile_path(self, account_id: str) -> Path:
        """Get the profile directory path for an account."""
        # Sanitize account_id for use as directory name
        safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in account_id)
        return self._profiles_dir / safe_id

    def build_browser_options(
        self,
        headless: bool = False,
        profile_path: Path | None = None,
        clean_session: bool = False,
    ) -> Any:
        """Build browser options.

        Args:
            headless: Whether to run in headless mode
            profile_path: Custom profile directory path (for account isolation)
            clean_session: If True, use temporary profile (no persistent data)
        """
        _, ChromiumOptions = self._import_drissionpage()
        options = ChromiumOptions()

        # Set browser path if available
        browser_path = self._resolve_browser_path()
        if browser_path:
            options.set_browser_path(browser_path)

        if clean_session or profile_path is None:
            # Use temporary user data directory - ensures clean session
            # DrissionPage doesn't have auto_user_data_dir, use tmp_path instead
            import tempfile
            tmp_dir = tempfile.mkdtemp(prefix="browser_profile_")
            options.set_user_data_path(tmp_dir)
            # Store tmp_dir for cleanup later
            options._tmp_profile_dir = tmp_dir

            # Enable incognito mode for clean sessions
            options.set_argument('--incognito')
        else:
            # Use persistent profile directory for account isolation
            profile_path.mkdir(parents=True, exist_ok=True)
            options.set_user_data_path(str(profile_path))

        # Common options
        options.set_argument('--no-first-run')
        options.set_argument('--disable-extensions')
        options.set_argument('--disable-plugins')
        options.set_argument('--disable-background-networking')
        options.set_argument('--disable-default-apps')
        options.set_argument('--disable-translate')
        options.set_argument('--disable-sync')

        if headless:
            options.headless(True)

        return options

    def create_session(
        self,
        headless: bool = False,
        account_id: str | None = None,
        clean_session: bool = False,
    ) -> BrowserSession:
        """Create a new browser session.

        Args:
            headless: Whether to run in headless mode
            account_id: Optional account ID for profile isolation
            clean_session: If True, use temporary profile (no persistent cookies)

        Returns:
            BrowserSession with a new browser instance
        """
        Chromium, _ = self._import_drissionpage()

        # Determine profile path
        profile_path = None
        if account_id and not clean_session:
            profile_path = self._get_profile_path(account_id)

        options = self.build_browser_options(
            headless=headless,
            profile_path=profile_path,
            clean_session=clean_session,
        )
        browser = Chromium(options)

        # Get temp profile dir if created (for cleanup)
        tmp_profile_dir = getattr(options, '_tmp_profile_dir', None)

        session_id = f"browser_{uuid4().hex[:8]}"
        session = BrowserSession(
            session_id=session_id,
            browser=browser,
            account_id=account_id,
            profile_path=profile_path,
            _tmp_profile_dir=tmp_profile_dir,
        )

        with self._sessions_lock:
            self._sessions[session_id] = session
            if account_id:
                self._account_sessions[account_id] = session_id

        logger.info(f"Created browser session: {session_id} (account={account_id}, clean={clean_session})")
        return session

    def acquire_session(
        self,
        account_id: str | None = None,
        headless: bool = False,
        clean_session: bool = False,
        timeout: float | None = None,
    ) -> BrowserSession:
        """Acquire a browser session (wait if limit reached).

        This method will block if the maximum number of sessions is reached,
        and wait for a session to be released.

        Args:
            account_id: Optional account ID for profile isolation
            headless: Whether to run in headless mode
            clean_session: If True, use temporary profile
            timeout: Maximum time to wait (None = wait forever)

        Returns:
            BrowserSession

        Raises:
            TimeoutError: If timeout is reached while waiting
        """
        # Check if account already has a session
        if account_id and not clean_session:
            existing_session = self.get_session_for_account(account_id)
            if existing_session:
                logger.info(f"Reusing existing session for account: {account_id}")
                return existing_session

        # Acquire semaphore (blocks if limit reached)
        acquired = self._session_semaphore.acquire(timeout=timeout)
        if not acquired:
            raise TimeoutError(
                f"Timeout waiting for available browser slot "
                f"(max={self._max_sessions}, active={self.get_active_count()})"
            )

        try:
            session = self.create_session(
                headless=headless,
                account_id=account_id,
                clean_session=clean_session,
            )
            return session
        except Exception:
            # Release semaphore if session creation failed
            self._session_semaphore.release()
            raise

    def release_session(self, session_id: str, close: bool = True) -> bool:
        """Release a browser session.

        Args:
            session_id: Session ID to release
            close: Whether to close the browser (True) or keep it for reuse (False)

        Returns:
            True if session was released, False if not found
        """
        with self._sessions_lock:
            session = self._sessions.get(session_id)
            if not session:
                return False

            # Remove from mappings
            del self._sessions[session_id]
            if session.account_id and session.account_id in self._account_sessions:
                del self._account_sessions[session.account_id]

        # Close browser if requested
        if close:
            session.close()
            logger.info(f"Released and closed session: {session_id}")
        else:
            logger.info(f"Released session (kept alive): {session_id}")

        # Release semaphore to allow waiting sessions
        self._session_semaphore.release()

        return True

    def get_session(self, session_id: str) -> BrowserSession | None:
        """Get a browser session by ID."""
        with self._sessions_lock:
            return self._sessions.get(session_id)

    def get_session_for_account(self, account_id: str) -> BrowserSession | None:
        """Get the browser session for a specific account."""
        with self._sessions_lock:
            session_id = self._account_sessions.get(account_id)
            if session_id:
                return self._sessions.get(session_id)
            return None

    def get_or_create_session(
        self,
        session_id: str | None = None,
        headless: bool = False,
        account_id: str | None = None,
    ) -> BrowserSession:
        """Get existing session or create a new one.

        Args:
            session_id: Optional session ID to get
            headless: Whether to run in headless mode if creating new
            account_id: Optional account ID for profile isolation

        Returns:
            BrowserSession
        """
        # Try to get by session_id
        if session_id:
            session = self.get_session(session_id)
            if session:
                return session

        # Try to get by account_id
        if account_id:
            session = self.get_session_for_account(account_id)
            if session:
                return session

        # Create new session
        return self.create_session(headless=headless, account_id=account_id)

    def close_session(self, session_id: str) -> bool:
        """Close a browser session."""
        return self.release_session(session_id, close=True)

    def close_all_sessions(self) -> int:
        """Close all browser sessions."""
        count = 0
        with self._sessions_lock:
            for session_id, session in list(self._sessions.items()):
                try:
                    session.close()
                    count += 1
                except Exception as e:
                    logger.warning(f"Failed to close session {session_id}: {e}")
            self._sessions.clear()
            self._account_sessions.clear()

        # Reset semaphore
        while self._session_semaphore._value < self._max_sessions:
            self._session_semaphore.release()

        logger.info(f"Closed {count} browser sessions")
        return count

    def get_active_count(self) -> int:
        """Get the number of active sessions."""
        with self._sessions_lock:
            return len(self._sessions)

    def get_max_sessions(self) -> int:
        """Get the maximum number of concurrent sessions."""
        return self._max_sessions

    def list_sessions(self) -> list[dict[str, Any]]:
        """List all active sessions."""
        with self._sessions_lock:
            return [
                {
                    "session_id": session.session_id,
                    "account_id": session.account_id,
                    "profile_path": str(session.profile_path) if session.profile_path else None,
                    "created_at": session.created_at.isoformat(),
                    "tab_count": len(session.tabs),
                }
                for session in self._sessions.values()
            ]

    def clear_account_profile(self, account_id: str) -> bool:
        """Clear the browser profile for an account.

        This removes all stored cookies and cache for the account.

        Args:
            account_id: Account ID to clear profile for

        Returns:
            True if profile was cleared, False if not found
        """
        profile_path = self._get_profile_path(account_id)
        if profile_path.exists():
            try:
                shutil.rmtree(profile_path)
                logger.info(f"Cleared browser profile for account: {account_id}")
                return True
            except Exception as e:
                logger.warning(f"Failed to clear profile for {account_id}: {e}")
                return False
        return False


# Global instance
_browser_manager: BrowserManager | None = None


def get_browser_manager() -> BrowserManager:
    """Get the global browser manager instance."""
    global _browser_manager
    if _browser_manager is None:
        _browser_manager = BrowserManager()
    return _browser_manager


def reset_browser_manager() -> None:
    """Reset the global browser manager instance (for testing)."""
    global _browser_manager
    if _browser_manager is not None:
        _browser_manager.close_all_sessions()
        _browser_manager = None
