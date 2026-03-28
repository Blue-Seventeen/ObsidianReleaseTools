from __future__ import annotations

from typing import Any

from browser.chromium import create_browser
from common.config import WechatPluginSettings


def create_browser_session(settings: WechatPluginSettings) -> Any:
    """根据当前设置创建浏览器会话对象。"""
    return create_browser(settings)
