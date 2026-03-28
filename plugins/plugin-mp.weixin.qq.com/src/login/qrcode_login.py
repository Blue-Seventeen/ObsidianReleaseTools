from __future__ import annotations

from typing import Any

from login.service import WechatMpLoginService


def login_by_qrcode(service: WechatMpLoginService, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """执行二维码登录快照读取。"""
    _ = payload or {}
    snapshot = service.snapshot()
    return {
        "login_mode": "qrcode",
        "logged_in": bool(snapshot.get("logged_in")),
        "state": snapshot,
    }
