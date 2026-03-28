from __future__ import annotations

import threading
import time
from typing import Any

from flask import Flask, jsonify, send_file

from common.config import WechatPluginSettings, load_settings
from common.constants import TMP_DIR
from login.service import WechatMpLoginService


class WechatLoginMonitorApp:
    """用于观察二维码登录状态的本地 Flask 面板。"""

    def __init__(self, settings: WechatPluginSettings | None = None) -> None:
        """初始化监控面板与共享状态。"""
        self.settings = settings or load_settings()
        self.login_service = WechatMpLoginService(settings=self.settings)
        self.stop_event = threading.Event()
        self.state_lock = threading.Lock()
        self.state: dict[str, Any] = {
            "status": "INIT",
            "status_text": "初始化中",
            "qr_src": "",
            "updated_at": 0,
            "logged_in": False,
            "error": "",
        }
        self.app = Flask(__name__)
        self._register_routes()

    def update_state(self) -> None:
        """刷新当前登录状态并尝试更新截图。"""
        try:
            snapshot = self.login_service.snapshot()
            with self.state_lock:
                self.state.update(snapshot)
                self.state["error"] = ""
            try:
                self.login_service.screenshot_panel()
            except Exception:
                pass
            if snapshot.get("qr_src"):
                try:
                    self.login_service.screenshot_qr()
                except Exception:
                    pass
        except Exception as exc:
            with self.state_lock:
                self.state["status"] = "ERROR"
                self.state["status_text"] = "监控异常"
                self.state["updated_at"] = int(time.time())
                self.state["error"] = str(exc)

    def watch_loop(self) -> None:
        """后台循环刷新登录状态。"""
        while not self.stop_event.is_set():
            self.update_state()
            time.sleep(0.5)

    def run_async(self) -> threading.Thread:
        """以后台线程方式启动状态监控循环。"""
        thread = threading.Thread(target=self.watch_loop, daemon=True)
        thread.start()
        return thread

    def _register_routes(self) -> None:
        """注册登录监控相关路由。"""
        @self.app.get("/")
        def index() -> tuple[dict[str, Any], int]:
            """返回监控面板入口说明。"""
            return {
                "plugin": "plugin-mp.weixin.qq.com",
                "service": "wechat-login-monitor",
                "routes": {
                    "state": "/api/state",
                    "qr_image": "/api/qr-image",
                    "page_image": "/api/page-image",
                    "refresh_qr": "/api/refresh-qr",
                },
            }, 200

        @self.app.get("/api/state")
        def api_state() -> tuple[dict[str, Any], int]:
            """返回当前登录状态。"""
            with self.state_lock:
                return dict(self.state), 200

        @self.app.get("/api/qr-image")
        def api_qr_image():
            """返回当前二维码截图。"""
            file_path = TMP_DIR / "wechat-login-qr.png"
            if not file_path.exists():
                return jsonify({"error": "二维码尚未生成"}), 404
            return send_file(file_path, mimetype="image/png")

        @self.app.get("/api/page-image")
        def api_page_image():
            """返回当前页面截图。"""
            file_path = TMP_DIR / "wechat-login-panel.png"
            if not file_path.exists():
                return jsonify({"error": "页面截图尚未生成"}), 404
            return send_file(file_path, mimetype="image/png")

        @self.app.post("/api/refresh-qr")
        def api_refresh_qr():
            """手动触发二维码刷新。"""
            try:
                self.login_service.refresh_qr_code()
                self.update_state()
                return {"ok": True, "message": "已刷新二维码"}, 200
            except Exception as exc:
                return {"ok": False, "message": str(exc)}, 400

    def run(self, host: str = "127.0.0.1", port: int = 9001) -> None:
        """启动监控应用。"""
        TMP_DIR.mkdir(parents=True, exist_ok=True)
        self.run_async()
        self.app.run(host=host, port=port, debug=False)


def create_login_monitor_app(settings: WechatPluginSettings | None = None) -> WechatLoginMonitorApp:
    """创建登录监控应用对象。"""
    return WechatLoginMonitorApp(settings=settings)
