from __future__ import annotations

from typing import TYPE_CHECKING

from account import get_wechat_account_schema

if TYPE_CHECKING:
    from web.app import WechatPluginWebConsole


def register_account_routes(console: "WechatPluginWebConsole") -> None:
    """注册账号上下文相关 HTTP 路由。"""
    app = console.app

    @app.get("/api/account/schema")
    def api_account_schema():
        """返回账号上下文字段定义。"""
        return {"ok": True, "result": get_wechat_account_schema()}, 200

    @app.post("/api/account/activate")
    def api_account_activate():
        """激活前端提交的账号上下文。"""
        payload = console._payload()
        result = console.activate_account(payload)
        return {"ok": True, "result": result}, 200

    @app.get("/api/account/active")
    def api_account_active():
        """返回当前激活账号摘要。"""
        return {"ok": True, "result": console.get_active_account_summary()}, 200

    @app.get("/api/account/sessions")
    def api_account_sessions():
        """列出当前进程中的账号会话摘要。"""
        return {"ok": True, "result": console.account_registry.list_states()}, 200

    @app.post("/api/account/sessions/clear")
    def api_account_sessions_clear():
        """清理指定账号的运行时会话。"""
        payload = console._payload()
        account_id = str(payload.get("account_id") or "").strip()
        if not account_id:
            raise ValueError("account_id is required")
        return {"ok": True, "result": {"cleared": console.account_registry.clear(account_id)}}, 200
