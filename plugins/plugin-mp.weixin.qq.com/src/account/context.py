from __future__ import annotations

from typing import Any

from common.config import WechatPluginSettings, build_settings
from common.models import AccountContext


def build_account_context(payload: dict[str, Any] | None = None) -> AccountContext:
    """把宿主平台传入的账号数据转换为插件内部统一模型。"""
    payload = payload or {}
    account_id = str(payload.get("account_id") or "").strip()
    if not account_id:
        raise ValueError("account_id is required")

    return AccountContext(
        account_id=account_id,
        display_name=str(payload.get("display_name") or "").strip(),
        appid=str(payload.get("appid") or "").strip(),
        appsecret=str(payload.get("appsecret") or "").strip(),
        cookie=str(payload.get("cookie") or "").strip(),
        username=str(payload.get("username") or "").strip(),
        password=str(payload.get("password") or "").strip(),
        author=str(payload.get("author") or "").strip(),
        thumb_image=str(payload.get("thumb_image") or "").strip(),
        attachment_directory_path=str(payload.get("attachment_directory_path") or "").strip(),
        extra={key: value for key, value in payload.items() if key not in {
            "account_id",
            "display_name",
            "appid",
            "appsecret",
            "cookie",
            "username",
            "password",
            "author",
            "thumb_image",
            "attachment_directory_path",
        }},
    )


def build_settings_from_account_context(
    account_context: AccountContext,
    *,
    base_settings: WechatPluginSettings | None = None,
) -> WechatPluginSettings:
    """把账号上下文中的账号级配置覆盖到运行时设置。"""
    overrides: dict[str, Any] = {
        "appid": account_context.appid,
        "appsecret": account_context.appsecret,
        "author": account_context.author,
        "thumb_image": account_context.thumb_image,
        "attachment_directory_path": account_context.attachment_directory_path,
    }
    for key in ("browser_profile_path", "publish_strategy"):
        if key in account_context.extra:
            overrides[key] = account_context.extra.get(key)
    return build_settings(overrides, base_settings=base_settings, persist_to_env=False, persist_tokens=False)
