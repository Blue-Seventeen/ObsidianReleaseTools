from __future__ import annotations

from typing import Any

from common.config import WechatPluginSettings
from common.constants import PORTABLE_BROWSER_CANDIDATES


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


def build_chromium_options(settings: WechatPluginSettings) -> Any:
    """根据插件设置构建 Chromium 启动参数。"""
    _, ChromiumOptions = _import_drissionpage()

    options = ChromiumOptions()
    browser_path = resolve_browser_path(settings)
    if browser_path:
        options.set_browser_path(browser_path)
    if settings.headless:
        options.headless(True)
    return options


def create_browser(settings: WechatPluginSettings) -> Any:
    """创建浏览器实例。"""
    Chromium, _ = _import_drissionpage()
    return Chromium(build_chromium_options(settings))
