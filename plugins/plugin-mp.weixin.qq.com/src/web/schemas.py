from __future__ import annotations

from typing import Any

from common.config import WechatPluginSettings


def settings_to_form_payload(settings: WechatPluginSettings) -> dict[str, Any]:
    """把运行时设置对象转换成前端表单需要的结构。"""
    return {
        "appid": settings.appid,
        "appsecret": settings.appsecret,
        "author": settings.author,
        "browser_path": settings.browser_path,
        "headless": settings.headless,
        "use_stable_token": settings.use_stable_token,
        "stable_force_refresh": settings.stable_force_refresh,
        "thumb_image": settings.default_thumb_image,
        "digest": settings.default_article_digest,
        "attachment_directory_path": settings.attachment_directory_path,
        "marktrans_style_id": settings.default_marktrans_style_id,
    }
