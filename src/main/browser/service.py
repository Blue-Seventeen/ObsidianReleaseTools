from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
from threading import RLock
from typing import Any


def _safe_segment(value: str, *, default: str) -> str:
    text = str(value or "").strip()
    safe = "".join(char if char.isalnum() or char in {"-", "_", "."} else "_" for char in text).strip("_")
    return safe or default


@dataclass(frozen=True)
class BrowserSessionKey:
    plugin_id: str
    account_id: str
    profile_path: str


class PlatformBrowserSession:
    """A platform-managed browser session handed to plugins as a controlled handle."""

    def __init__(
        self,
        *,
        provider: PlatformBrowserProvider,
        key: BrowserSessionKey,
        browser_path: str = "",
        headless: bool = False,
        incognito: bool = False,
        delete_profile_on_close: bool = False,
    ) -> None:
        self.provider = provider
        self.key = key
        self.browser_path = str(browser_path or "").strip()
        self.headless = bool(headless)
        self.incognito = bool(incognito)
        self.delete_profile_on_close = bool(delete_profile_on_close)
        self._browser: Any | None = None
        self._lock = RLock()

    @property
    def plugin_id(self) -> str:
        return self.key.plugin_id

    @property
    def account_id(self) -> str:
        return self.key.account_id

    @property
    def profile_path(self) -> str:
        return self.key.profile_path

    def get_browser(self) -> Any:
        """Create or return the underlying browser object.

        The raw object remains owned by the platform. Plugins should use this
        handle only for the duration of the task and should not close it.
        """

        with self._lock:
            if self._browser is None:
                self._browser = self.provider.create_browser(
                    browser_path=self.browser_path,
                    profile_path=self.profile_path,
                    headless=self.headless,
                    incognito=self.incognito,
                )
            return self._browser

    def latest_tab(self) -> Any:
        browser = self.get_browser()
        tab = getattr(browser, "latest_tab", None)
        if tab is not None:
            return tab
        new_tab = getattr(browser, "new_tab", None)
        if callable(new_tab):
            return new_tab()
        raise RuntimeError("Browser instance does not expose a usable tab.")

    def open_url(self, url: str) -> Any:
        tab = self.latest_tab()
        tab.get(url)
        return tab

    def close(self) -> None:
        with self._lock:
            browser = self._browser
            self._browser = None
        if browser is None:
            self._delete_profile_if_needed()
            return
        for method_name in ("quit", "close"):
            method = getattr(browser, method_name, None)
            if callable(method):
                try:
                    method()
                except Exception:
                    pass
                break
        self._delete_profile_if_needed()

    def _delete_profile_if_needed(self) -> None:
        if not self.delete_profile_on_close:
            return
        try:
            shutil.rmtree(self.profile_path, ignore_errors=True)
        except Exception:
            pass


class PlatformBrowserProvider:
    """Owns browser lifecycle, profile paths, and browser object reuse."""

    def __init__(
        self,
        *,
        state_root: str | Path,
        default_browser_path: str = "",
        default_headless: bool = False,
    ) -> None:
        self.state_root = Path(state_root)
        self.default_browser_path = str(default_browser_path or "").strip()
        self.default_headless = bool(default_headless)
        self._sessions: dict[BrowserSessionKey, PlatformBrowserSession] = {}
        self._lock = RLock()

    def get_session(
        self,
        *,
        plugin_id: str,
        account_id: str = "default",
        profile_path: str = "",
        browser_path: str = "",
        headless: bool | None = None,
        incognito: bool = False,
        reuse: bool = True,
        delete_profile_on_close: bool = False,
    ) -> PlatformBrowserSession:
        normalized_plugin_id = _safe_segment(plugin_id, default="plugin")
        normalized_account_id = _safe_segment(account_id, default="default")
        resolved_profile_path = str(profile_path or "").strip()
        if not resolved_profile_path:
            resolved_profile_path = str(
                self.state_root / "browser_profiles" / normalized_plugin_id / normalized_account_id
            )
        profile = Path(resolved_profile_path)
        profile.mkdir(parents=True, exist_ok=True)

        key = BrowserSessionKey(
            plugin_id=normalized_plugin_id,
            account_id=normalized_account_id,
            profile_path=str(profile.resolve(strict=False)),
        )
        old_session: PlatformBrowserSession | None = None
        with self._lock:
            if not reuse:
                old_session = self._sessions.pop(key, None)
            session = self._sessions.get(key)
            if session is None:
                session = PlatformBrowserSession(
                    provider=self,
                    key=key,
                    browser_path=str(browser_path or self.default_browser_path or "").strip(),
                    headless=self.default_headless if headless is None else bool(headless),
                    incognito=incognito,
                    delete_profile_on_close=delete_profile_on_close,
                )
                self._sessions[key] = session
        if old_session is not None:
            old_session.close()
        return session

    def create_task_session(
        self,
        *,
        plugin_id: str,
        account_id: str = "default",
        task_id: str,
        browser_path: str = "",
        headless: bool | None = None,
        incognito: bool = False,
    ) -> PlatformBrowserSession:
        """Create a clean task-scoped browser session for one-off flows."""

        normalized_plugin_id = _safe_segment(plugin_id, default="plugin")
        normalized_task_id = _safe_segment(task_id, default="task")
        profile_path = (
            self.state_root
            / "browser_profiles"
            / "_temporary"
            / normalized_plugin_id
            / normalized_task_id
        )
        return self.get_session(
            plugin_id=plugin_id,
            account_id=f"task_{normalized_task_id}",
            profile_path=str(profile_path),
            browser_path=browser_path,
            headless=headless,
            incognito=incognito,
            reuse=False,
            delete_profile_on_close=True,
        )

    def create_browser(
        self,
        *,
        browser_path: str = "",
        profile_path: str = "",
        headless: bool = False,
        incognito: bool = False,
    ) -> Any:
        Chromium, ChromiumOptions = self._import_drissionpage()
        options = ChromiumOptions()
        if browser_path:
            options.set_browser_path(browser_path)
        if profile_path:
            options.set_user_data_path(profile_path)
        if incognito:
            options.set_argument("--incognito")
        for argument in (
            "--no-first-run",
            "--disable-extensions",
            "--disable-plugins",
            "--disable-background-networking",
            "--disable-default-apps",
            "--disable-translate",
            "--disable-sync",
        ):
            options.set_argument(argument)
        if headless:
            options.headless(True)
        return Chromium(options)

    def close_session(self, *, plugin_id: str, account_id: str, profile_path: str = "") -> bool:
        normalized_plugin_id = _safe_segment(plugin_id, default="plugin")
        normalized_account_id = _safe_segment(account_id, default="default")
        resolved_profile_path = str(profile_path or "").strip()
        if not resolved_profile_path:
            resolved_profile_path = str(
                self.state_root / "browser_profiles" / normalized_plugin_id / normalized_account_id
            )
        key = BrowserSessionKey(
            plugin_id=normalized_plugin_id,
            account_id=normalized_account_id,
            profile_path=str(Path(resolved_profile_path).resolve(strict=False)),
        )
        with self._lock:
            session = self._sessions.pop(key, None)
        if session is None:
            return False
        session.close()
        return True

    def release_session(self, session: PlatformBrowserSession, *, close: bool = True) -> bool:
        """Remove a session handle from provider tracking and optionally close it."""

        with self._lock:
            current = self._sessions.get(session.key)
            if current is not session:
                return False
            self._sessions.pop(session.key, None)
        if close:
            session.close()
        return True

    def close_all(self) -> None:
        with self._lock:
            sessions = list(self._sessions.values())
            self._sessions.clear()
        for session in sessions:
            session.close()

    def _import_drissionpage(self) -> tuple[Any, Any]:
        try:
            from DrissionPage import Chromium, ChromiumOptions
            from DrissionPage.common import Settings
        except ImportError as exc:
            raise RuntimeError(
                "DrissionPage is required for platform-managed browser automation."
            ) from exc
        Settings.set_language("zh_cn")
        return Chromium, ChromiumOptions


class BrowserService:
    """Platform service facade for browser lifecycle management."""

    def __init__(
        self,
        *,
        state_root: str | Path,
        default_browser_path: str = "",
        default_headless: bool = False,
    ) -> None:
        self.provider = PlatformBrowserProvider(
            state_root=state_root,
            default_browser_path=default_browser_path,
            default_headless=default_headless,
        )

    def get_provider(self) -> PlatformBrowserProvider:
        return self.provider

    def close_all(self) -> None:
        self.provider.close_all()


__all__ = ["BrowserService", "PlatformBrowserProvider", "PlatformBrowserSession"]
