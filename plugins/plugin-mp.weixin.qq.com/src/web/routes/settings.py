from __future__ import annotations

from typing import TYPE_CHECKING

from web.schemas import settings_to_form_payload

if TYPE_CHECKING:
    from web.app import WechatPluginWebConsole


def register_settings_routes(console: "WechatPluginWebConsole") -> None:
    """注册系统设置相关 HTTP 路由。"""
    app = console.app

    @app.get("/api/settings")
    def api_settings():
        """读取当前持久化设置并返回给前端。"""
        settings = console._load_persisted_settings()
        return {
            "ok": True,
            "persisted": console.has_persisted_settings(),
            "settings": settings_to_form_payload(settings),
            "persisted_path": str(console.env_file),
        }, 200

    @app.post("/api/settings/persist")
    def api_settings_persist():
        """把前端提交的设置持久化到本地 `.env`。"""
        payload = console._payload()
        settings = console._build_persisted_settings(payload)
        persist_path = console.persist_settings(settings)
        return {
            "ok": True,
            "message": "已持久化保存到插件本地配置文件",
            "persisted_path": str(persist_path),
            "settings": settings_to_form_payload(settings),
        }, 200

    @app.post("/api/settings/clear")
    def api_settings_clear():
        """清空本地持久化设置。"""
        console.clear_persisted_settings()
        return {
            "ok": True,
            "message": "已清理插件本地持久化配置",
            "persisted_path": str(console.env_file),
        }, 200
