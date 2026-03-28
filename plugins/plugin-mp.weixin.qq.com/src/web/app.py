from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

from flask import Flask, render_template, request


SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from account import AccountSessionRegistry, build_account_context, build_settings_from_account_context
from api.dispatcher import WechatOpenApiDispatcher
from article.service import WechatArticleService
from common.config import (
    DEFAULT_ENV_FILE,
    WechatPluginSettings,
    build_settings,
    clear_persisted_settings,
    has_persisted_settings,
    load_settings,
    persist_settings,
)
from login.service import WechatMpLoginService
from publish.service import WechatPublishService
from web.routes.account import register_account_routes
from web.routes.article import register_article_routes
from web.routes.login import register_login_routes
from web.routes.marktrans import register_marktrans_console_routes
from web.routes.openapi import register_openapi_routes
from web.routes.publish import register_publish_routes
from web.routes.settings import register_settings_routes


class WechatPluginWebConsole:
    """微信公众号插件本地 Web 控制台装配器。"""

    def __init__(self, env_file: Path | None = None) -> None:
        """初始化控制台、账号注册表和 Flask 应用。"""
        self.env_file = env_file or DEFAULT_ENV_FILE
        self.login_service: WechatMpLoginService | None = None
        self.account_registry = AccountSessionRegistry()
        self.app = Flask(
            __name__,
            template_folder=str(Path(__file__).resolve().parent / "templates"),
            static_folder=str(Path(__file__).resolve().parent / "static"),
        )
        self._register_routes()

    def _load_persisted_settings(self) -> WechatPluginSettings:
        """加载本地持久化配置。"""
        return load_settings(env_file=self.env_file, persist_to_env=True, persist_tokens=True)

    def has_persisted_settings(self) -> bool:
        """判断当前是否存在本地持久化配置。"""
        return has_persisted_settings(self.env_file)

    def persist_settings(self, settings: WechatPluginSettings) -> Path:
        """持久化保存插件配置到 `.env`。"""
        return persist_settings(settings, self.env_file)

    def clear_persisted_settings(self) -> None:
        """清理本地持久化配置。"""
        clear_persisted_settings(self.env_file)

    def _extract_account_payload(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        """从请求参数中提取账号上下文载荷。"""
        payload = payload or {}
        account_context = payload.get("account_context")
        if isinstance(account_context, dict):
            return account_context
        if payload.get("account_id"):
            return payload
        return None

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        """激活指定账号上下文，并返回账号摘要。"""
        account_payload = self._extract_account_payload(payload) or payload
        account_context = build_account_context(account_payload)
        state = self.account_registry.activate(account_context)
        return {
            "active": True,
            "account_id": state.account_context.account_id,
            "display_name": state.account_context.display_name,
            "browser_session_id": state.browser_session_id,
        }

    def get_active_account_summary(self) -> dict[str, Any]:
        """获取当前激活账号的摘要信息。"""
        state = self.account_registry.get_active()
        if state is None:
            return {"active": False}
        return {
            "active": True,
            "account_id": state.account_context.account_id,
            "display_name": state.account_context.display_name,
            "browser_session_id": state.browser_session_id,
        }

    def _build_runtime_settings(self, payload: dict[str, Any] | None = None) -> WechatPluginSettings:
        """把本地配置、账号上下文和当前请求参数合并成运行时设置。"""
        payload = payload or {}
        base_settings = self._load_persisted_settings()

        account_payload = self._extract_account_payload(payload)
        if account_payload:
            account_context = build_account_context(account_payload)
            self.account_registry.activate(account_context)
            base_settings = build_settings_from_account_context(account_context, base_settings=base_settings)
        else:
            active_state = self.account_registry.get_active()
            if active_state is not None:
                base_settings = build_settings_from_account_context(active_state.account_context, base_settings=base_settings)

        return build_settings(
            payload,
            base_settings=base_settings,
            env_file=self.env_file,
            persist_to_env=False,
            persist_tokens=False,
        )

    def _build_persisted_settings(self, payload: dict[str, Any] | None = None) -> WechatPluginSettings:
        """构建用于持久化写入的设置对象。"""
        settings = build_settings(
            payload or {},
            base_settings=self._load_persisted_settings(),
            env_file=self.env_file,
            persist_to_env=True,
            persist_tokens=True,
        )
        return replace(
            settings,
            stable_access_token="",
            stable_access_token_expires_at=0,
        )

    def _snapshot_login_state(self) -> dict[str, Any]:
        """读取当前登录状态，并尽量刷新二维码与页面截图。"""
        if not self.login_service:
            return {
                "status": "NOT_STARTED",
                "status_text": "登录会话尚未启动",
                "qr_src": "",
                "updated_at": 0,
                "logged_in": False,
                "error": "",
            }

        snapshot = self.login_service.snapshot()
        try:
            self.login_service.screenshot_panel(file_name="wechat-login-panel.png")
        except Exception:
            pass
        if snapshot.get("qr_src"):
            try:
                self.login_service.screenshot_qr(file_name="wechat-login-qr.png")
            except Exception:
                pass
        return snapshot

    def _payload(self) -> dict[str, Any]:
        """统一读取当前请求体 JSON。"""
        return request.get_json(silent=True) or {}

    def _create_publish_service(self, payload: dict[str, Any] | None = None) -> WechatPublishService:
        """基于当前运行时设置创建发布服务。"""
        return WechatPublishService(settings=self._build_runtime_settings(payload))

    def _create_article_service(self) -> WechatArticleService:
        """创建文章管理服务。"""
        return WechatArticleService()

    def _create_api_service(self, payload: dict[str, Any] | None = None) -> WechatOpenApiDispatcher:
        """基于当前运行时设置创建 OpenAPI 调度服务。"""
        return WechatOpenApiDispatcher(settings=self._build_runtime_settings(payload))

    def _register_routes(self) -> None:
        """注册控制台基础路由和分模块路由。"""
        @self.app.get("/")
        def index():
            """渲染控制台首页。"""
            return render_template("index.html")

        @self.app.get("/api/health")
        def api_health():
            """返回控制台健康状态。"""
            return {"plugin": "plugin-mp.weixin.qq.com", "status": "ok"}, 200

        register_settings_routes(self)
        register_account_routes(self)
        register_login_routes(self)
        register_publish_routes(self)
        register_article_routes(self)
        register_openapi_routes(self)
        register_marktrans_console_routes(self.app)

        @self.app.errorhandler(Exception)
        def handle_error(exc: Exception):
            """统一把未处理异常转换为 JSON 错误响应。"""
            return {"ok": False, "message": str(exc)}, 400

    def close(self) -> None:
        """关闭控制台内部持有的登录会话。"""
        if self.login_service:
            self.login_service.close()
            self.login_service = None


def create_plugin_web_console(env_file: Path | None = None) -> WechatPluginWebConsole:
    """创建控制台对象。"""
    return WechatPluginWebConsole(env_file=env_file)


def create_plugin_web_app(env_file: Path | None = None) -> Flask:
    """创建 Flask 应用对象，供 `app.py` 和测试使用。"""
    return create_plugin_web_console(env_file=env_file).app
