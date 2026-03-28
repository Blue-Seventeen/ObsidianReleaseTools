from __future__ import annotations

from typing import TYPE_CHECKING

from flask import jsonify, send_file

from common.constants import TMP_DIR
from login.service import WechatMpLoginService

if TYPE_CHECKING:
    from web.app import WechatPluginWebConsole


def register_login_routes(console: "WechatPluginWebConsole") -> None:
    """注册登录管理相关 HTTP 路由。"""
    app = console.app

    @app.post("/api/login/start")
    def api_login_start():
        """启动一个新的登录会话。"""
        payload = console._payload()
        settings = console._build_runtime_settings(payload)
        if console.login_service:
            console.login_service.close()
        console.login_service = WechatMpLoginService(settings=settings)
        state = console._snapshot_login_state()
        return {"ok": True, "message": "已启动登录会话", "state": state}, 200

    @app.get("/api/login/state")
    def api_login_state():
        """返回当前登录状态快照。"""
        return {"ok": True, "state": console._snapshot_login_state()}, 200

    @app.post("/api/login/refresh-qr")
    def api_login_refresh_qr():
        """刷新二维码并返回最新状态。"""
        if not console.login_service:
            return {"ok": False, "message": "登录会话尚未启动"}, 400
        console.login_service.refresh_qr_code()
        return {"ok": True, "state": console._snapshot_login_state()}, 200

    @app.post("/api/login/stop")
    def api_login_stop():
        """关闭当前登录会话。"""
        if console.login_service:
            console.login_service.close()
            console.login_service = None
        return {"ok": True, "message": "已关闭登录会话"}, 200

    @app.get("/api/login/qr-image")
    def api_login_qr_image():
        """返回登录二维码图片。"""
        file_path = TMP_DIR / "wechat-login-qr.png"
        if not file_path.exists():
            return jsonify({"ok": False, "message": "二维码尚未生成"}), 404
        return send_file(file_path, mimetype="image/png")

    @app.get("/api/login/page-image")
    def api_login_page_image():
        """返回登录页截图。"""
        file_path = TMP_DIR / "wechat-login-panel.png"
        if not file_path.exists():
            return jsonify({"ok": False, "message": "页面截图尚未生成"}), 404
        return send_file(file_path, mimetype="image/png")
