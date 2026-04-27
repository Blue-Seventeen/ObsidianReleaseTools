from __future__ import annotations

from typing import Any

from common.config import WechatPluginSettings
from common.constants import PORTABLE_BROWSER_CANDIDATES, REPO_ROOT


def _import_drissionpage() -> tuple[Any, Any]:
    """导入 DrissionPage 相关对象，并统一设置中文环境。"""
    try:
        from DrissionPage import Chromium, ChromiumOptions
        from DrissionPage.common import Settings
    except ImportError as exc:
        raise RuntimeError(
            "当前环境未安装 DrissionPage，无法启用微信公众号扫码登录能力。"
        ) from exc

    Settings.set_language("zh_cn")
    return Chromium, ChromiumOptions


def resolve_browser_path(settings: WechatPluginSettings) -> str:
    """解析当前应使用的浏览器可执行文件路径。"""
    if settings.browser_path:
        return settings.browser_path

    for candidate in PORTABLE_BROWSER_CANDIDATES:
        if candidate.exists():
            return str(candidate)

    return ""


def resolve_browser_profile_path(settings: WechatPluginSettings, account_id: str = "default") -> str:
    """Resolve a persistent browser profile path for an account."""
    if settings.browser_profile_path:
        return settings.browser_profile_path

    safe_account_id = "".join(
        char if char.isalnum() or char in {"-", "_", "."} else "_"
        for char in str(account_id or "default")
    ).strip("_") or "default"
    return str(REPO_ROOT / "res" / "state" / "browser_profiles" / "plugin-mp.weixin.qq.com" / safe_account_id)


def build_chromium_options(
    settings: WechatPluginSettings,
    incognito: bool = True,
    user_data_path: str = "",
) -> Any:
    """根据插件设置构建 Chromium 启动参数。

    Args:
        settings: 插件配置
        incognito: 是否使用无痕模式（默认 True）
    """
    _, ChromiumOptions = _import_drissionpage()

    options = ChromiumOptions()
    browser_path = resolve_browser_path(settings)
    if browser_path:
        options.set_browser_path(browser_path)

    if user_data_path:
        options.set_user_data_path(user_data_path)

    # Always use incognito mode for clean sessions unless a persistent profile is requested.
    if incognito:
        options.set_argument('--incognito')

    # Common clean session options
    options.set_argument('--no-first-run')
    options.set_argument('--disable-extensions')
    options.set_argument('--disable-plugins')
    options.set_argument('--disable-background-networking')
    options.set_argument('--disable-default-apps')
    options.set_argument('--disable-translate')
    options.set_argument('--disable-sync')

    if settings.headless:
        options.headless(True)
    return options


def create_browser(
    settings: WechatPluginSettings,
    incognito: bool = True,
    user_data_path: str = "",
) -> Any:
    """创建浏览器实例。

    Args:
        settings: 插件配置
        incognito: 是否使用无痕模式（默认 True）
    """
    Chromium, _ = _import_drissionpage()
    return Chromium(build_chromium_options(settings, incognito=incognito, user_data_path=user_data_path))
