from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from browser.chromium import create_browser
from common.config import WechatPluginSettings, load_settings
from common.constants import LOGIN_SUCCESS_URL_KEYWORDS, QR_SELECTORS, RESCAN_SELECTORS, SUCCESS_ICON_SELECTORS, SUCCESS_TITLE_SELECTORS, TMP_DIR


class WechatMpLoginService:
    """微信公众号扫码登录服务。"""

    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        browser: Any | None = None,
        home_tab: Any | None = None,
    ) -> None:
        """初始化登录服务、浏览器实例和主页标签页。

        Args:
            settings: 插件配置
            browser: 外部提供的浏览器实例（由平台侧创建和管理）
            home_tab: 外部提供的标签页实例（由平台侧分配）
        """
        self.settings = settings or load_settings()
        self.browser = browser
        self.home_tab = home_tab
        self._opened = False
        # Track whether browser was provided externally (don't close if so)
        self._external_browser = browser is not None
        TMP_DIR.mkdir(parents=True, exist_ok=True)

    def ensure_session(self, tab: Any | None = None) -> Any:
        """确保浏览器会话和主页标签页已准备好。

        Args:
            tab: 可选的外部标签页实例（由平台侧分配）

        Returns:
            当前使用的标签页实例
        """
        # Use provided tab if available
        if tab is not None:
            self.home_tab = tab

        if self.browser is None:
            self.browser = create_browser(self.settings)
        if self.home_tab is None:
            self.home_tab = self.browser.latest_tab
        if not self._opened:
            self.home_tab.get(self.settings.login_url)
            self._opened = True
        return self.home_tab

    def _find_first(self, selectors: tuple[str, ...], timeout: float = 0.5, tab: Any | None = None) -> Any | None:
        """按顺序查找第一个命中的页面元素。"""
        target_tab = tab or self.ensure_session()
        for selector in selectors:
            element = target_tab.ele(selector, timeout=timeout)
            if element:
                return element
        return None

    def login_status_check(self) -> bool:
        """通过新标签页检查当前会话是否已经登录。"""
        self.ensure_session()
        check_tab = self.browser.new_tab(url=self.settings.login_url)
        try:
            self.browser.activate_tab(check_tab)
            current_url = check_tab.url or ""
            return any(flag in current_url for flag in LOGIN_SUCCESS_URL_KEYWORDS)
        finally:
            check_tab.close()

    def is_logged_in(self, tab: Any | None = None) -> bool:
        """判断指定标签页是否处于已登录状态。"""
        target_tab = tab or self.ensure_session()
        current_url = target_tab.url or ""
        return any(flag in current_url for flag in LOGIN_SUCCESS_URL_KEYWORDS)

    def get_qr_element(self, tab: Any | None = None) -> Any:
        """获取登录页二维码元素。"""
        qr_element = self._find_first(QR_SELECTORS, timeout=1, tab=tab)
        if not qr_element:
            raise RuntimeError(f"未找到登录二维码元素，尝试过定位器：{QR_SELECTORS}")
        return qr_element

    def get_qr_src(self, tab: Any | None = None) -> str:
        """获取二维码图片地址。"""
        src = self.get_qr_element(tab=tab).attr("src") or ""
        if src.startswith("/"):
            return f"https://mp.weixin.qq.com{src}"
        return src

    def screenshot_qr(self, file_name: str = "wechat-login-qr.png", tab: Any | None = None) -> Path:
        """截取二维码图片并保存到临时目录。"""
        file_path = TMP_DIR / file_name
        self.get_qr_element(tab=tab).get_screenshot(path=str(file_path))
        return file_path

    def screenshot_panel(self, file_name: str = "wechat-login-panel.png", tab: Any | None = None) -> Path:
        """截取当前登录页面面板截图。"""
        file_path = TMP_DIR / file_name
        target_tab = tab or self.ensure_session()
        target_tab.get_screenshot(path=str(file_path), full_page=False)
        return file_path

    def detect_status(self, tab: Any | None = None) -> tuple[str, str]:
        """识别当前登录页的状态文本与状态码。"""
        target_tab = tab or self.ensure_session()

        if self.is_logged_in(tab=target_tab):
            return "LOGGED_IN", "已登录成功"

        title_element = self._find_first(SUCCESS_TITLE_SELECTORS, timeout=0.2, tab=target_tab)
        if title_element and "扫码成功" in (title_element.text or ""):
            return "SCANNED", "扫码成功，请在微信中确认登录"

        icon_element = self._find_first(SUCCESS_ICON_SELECTORS, timeout=0.2, tab=target_tab)
        if icon_element:
            return "SCANNED", "扫码成功，请在微信中确认登录"

        rescan_element = self._find_first(RESCAN_SELECTORS, timeout=0.2, tab=target_tab)
        if rescan_element and "重新扫码" in (rescan_element.text or ""):
            return "EXPIRED", "二维码已失效，请重新扫码"

        return "WAIT_SCAN", "等待扫码"

    def refresh_qr_code(self, tab: Any | None = None) -> bool:
        """点击“重新扫码”入口刷新二维码。"""
        target_tab = tab or self.ensure_session()
        rescan_element = self._find_first(RESCAN_SELECTORS, timeout=1, tab=target_tab)
        if not rescan_element:
            raise RuntimeError("未找到“重新扫码”入口")
        rescan_element.click()
        return True

    def snapshot(self, tab: Any | None = None) -> dict[str, Any]:
        """返回当前登录状态快照。"""
        target_tab = tab or self.ensure_session()
        qr_src = ""
        try:
            qr_src = self.get_qr_src(tab=target_tab)
        except Exception:
            pass

        status, status_text = self.detect_status(tab=target_tab)
        return {
            "status": status,
            "status_text": status_text,
            "qr_src": qr_src,
            "updated_at": int(time.time()),
            "logged_in": status == "LOGGED_IN",
            "login_url": self.settings.login_url,
        }

    def extract_credentials(self, tab: Any | None = None) -> dict[str, Any]:
        """Extract serializable WeChat session credentials from the active tab."""

        target_tab = tab or self.ensure_session()
        credentials: dict[str, Any] = {
            "login_method": "qrcode",
            "logged_in_at": datetime.now(timezone.utc).isoformat(),
        }

        current_url = str(getattr(target_tab, "url", "") or "")
        if current_url:
            credentials["current_url"] = current_url
            query = parse_qs(urlparse(current_url).query)
            token_values = query.get("token") or []
            if token_values:
                credentials["token"] = token_values[0]

        cookies_method = getattr(target_tab, "cookies", None)
        if callable(cookies_method):
            try:
                normalized_cookies = self._normalize_cookies(cookies_method())
                if normalized_cookies:
                    credentials["cookie"] = normalized_cookies
            except Exception:
                pass

        return credentials

    def extract_session_summary(self, tab: Any | None = None) -> dict[str, Any]:
        """Return non-secret session state for platform account records."""

        target_tab = tab or self.ensure_session()
        snapshot = self.snapshot(tab=target_tab)
        return {
            "login_method": "qrcode",
            "status": "logged_in" if snapshot.get("logged_in") else "unknown",
            "login_url": snapshot.get("login_url", ""),
            "current_url": str(getattr(target_tab, "url", "") or ""),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    def _normalize_cookies(self, cookies: Any) -> dict[str, str]:
        if isinstance(cookies, dict):
            return {str(key): str(value) for key, value in cookies.items() if key}
        if isinstance(cookies, list):
            result: dict[str, str] = {}
            for item in cookies:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("name") or "").strip()
                value = str(item.get("value") or "")
                if name:
                    result[name] = value
            return result
        return {}

    def login_by_qr_code(self, file_name: str = "wechat-login-qr.png", tab: Any | None = None) -> Path:
        """按二维码登录模式获取二维码或成功页截图。"""
        if self.login_status_check():
            return self.screenshot_panel(file_name="wechat-login-success.png", tab=tab)
        return self.screenshot_qr(file_name=file_name, tab=tab)

    def close(self) -> None:
        """关闭当前浏览器实例并清理引用。

        注意：如果浏览器是由平台侧提供的外部实例，则不会关闭它，
        只清理本地引用。浏览器生命周期由平台侧的 BrowserManager 管理。
        """
        # Don't close externally-provided browsers - they are managed by platform
        if not self._external_browser and self.browser is not None:
            try:
                self.browser.quit()
            finally:
                self.browser = None
                self.home_tab = None
                self._opened = False
        else:
            # Just clear references for external browser
            self.browser = None
            self.home_tab = None
            self._opened = False
