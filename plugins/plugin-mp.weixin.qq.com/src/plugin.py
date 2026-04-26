from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from account import AccountSessionRegistry, build_account_context, build_settings_from_account_context, get_wechat_account_schema
from api.dispatcher import WechatOpenApiDispatcher
from article.service import WechatArticleService
from common.config import WechatPluginSettings, load_settings
from common.models import PluginMetadata
from common.result import ok_result
from login.monitor_app import WechatLoginMonitorApp, create_login_monitor_app
from login.service import WechatMpLoginService
from marktrans.service import MarkTransService
from metrics.service import WechatMetricsService
from plugin_base import ArticlePlatformPlugin
from publish.service import WechatDraftPublisher, WechatPublishService
from web.app import create_plugin_web_app


class WechatMpPlugin(ArticlePlatformPlugin):
    """微信公众号插件统一入口。

    这个类既要兼容当前已实现的微信能力，也要对齐模板插件的标准接口。
    """

    metadata = PluginMetadata(
        plugin_id="plugin-mp.weixin.qq.com",
        platform="mp.weixin.qq.com",
        version="0.1.0",
    )

    def __init__(self, settings: WechatPluginSettings | None = None) -> None:
        """初始化插件全局设置与运行时账号注册表。"""
        self.settings = settings or load_settings()
        self.account_registry = AccountSessionRegistry()

    def get_manifest(self) -> dict[str, Any]:
        """返回插件基础清单信息，供宿主系统读取。"""
        return {
            "id": self.metadata.plugin_id,
            "platform": self.metadata.platform,
            "version": self.metadata.version,
            "entry": "src/plugin.py",
        }

    def get_capabilities(self) -> dict[str, Any]:
        """声明当前插件已经支持的能力集合。"""
        return {
            "auth_modes": ["cookie", "password", "qrcode"],
            "content_inputs": ["markdown", "html", "ast", "file_path"],
            "publish_modes": ["draft", "one_click"],
            "article_ops": ["list", "get", "delete", "update"],
            "draft_ops": ["create"],
            "asset_ops": ["upload"],
            "quota_ops": ["query"],
            "analytics_ops": [],
            "challenge_types": ["qrcode"],
            "message_queue": {
                "poll": True,
                "ack": True,
                "action_callback": False,
            },
            "web_console": True,
        }

    def get_config_schema(self) -> dict[str, Any]:
        """返回插件级配置字段定义。"""
        return {
            "title": "WeChat Plugin Config",
            "properties": {
                "browser_path": {"type": "string"},
                "headless": {"type": "boolean"},
                "author": {"type": "string"},
                "thumb_image": {"type": "string"},
                "attachment_directory_path": {"type": "string"},
                "marktrans_style_id": {"type": "integer"},
                "use_stable_token": {"type": "boolean"},
                "stable_force_refresh": {"type": "boolean"},
            },
        }

    def get_account_schema(self) -> dict[str, Any]:
        """返回账号上下文字段定义。"""
        return get_wechat_account_schema()

    def get_style_templates(self) -> dict[str, Any]:
        """Return the available MarkTrans style templates for the platform."""
        service = self.create_marktrans_service()
        styles = service.list_styles()
        active_style = service.get_active_style()
        return {
            "items": styles,
            "active": active_style,
            "default_style_id": int(self.settings.default_marktrans_style_id or 0),
        }

    def validate_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        """校验插件级配置是否可以生成可运行设置。"""
        settings = self._build_runtime_settings(payload)
        return {
            "valid": True,
            "browser_path": settings.browser_path,
            "headless": settings.headless,
            "author": settings.author,
        }

    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]:
        """校验宿主平台注入的账号上下文是否完整。"""
        account_context = build_account_context(payload)
        return {
            "valid": True,
            "account_id": account_context.account_id,
            "display_name": account_context.display_name,
            "has_app_credentials": bool(account_context.appid and account_context.appsecret),
            "has_cookie": bool(account_context.cookie),
            "has_password": bool(account_context.username and account_context.password),
        }

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        """激活当前账号上下文，并同步覆盖插件运行时设置。"""
        account_context = build_account_context(payload)
        self.account_registry.activate(account_context)
        self.settings = build_settings_from_account_context(account_context, base_settings=self.settings)
        return self.get_active_account()

    def get_active_account(self) -> dict[str, Any]:
        """返回当前处于激活状态的账号摘要。"""
        state = self.account_registry.get_active()
        if state is None:
            return {"active": False}
        return {
            "active": True,
            "account_id": state.account_context.account_id,
            "display_name": state.account_context.display_name,
            "browser_session_id": state.browser_session_id,
        }

    def get_session_state(self) -> dict[str, Any]:
        """获取当前插件配置下的登录会话快照。"""
        service = self.create_login_service()
        try:
            return service.snapshot()
        finally:
            service.close()

    def create_login_service(self, browser: Any | None = None, tab: Any | None = None) -> WechatMpLoginService:
        """创建登录服务实例。

        Args:
            browser: 外部提供的浏览器实例（由平台侧创建和管理）
            tab: 外部提供的标签页实例（由平台侧分配）
        """
        return WechatMpLoginService(settings=self.settings, browser=browser, home_tab=tab)

    def create_login_monitor(self) -> WechatLoginMonitorApp:
        """创建登录监控小应用。"""
        return create_login_monitor_app(settings=self.settings)

    def create_publish_service(self) -> WechatPublishService:
        """创建发布服务实例。"""
        return WechatPublishService(settings=self.settings)

    def create_article_service(self) -> WechatArticleService:
        """创建文章管理服务实例。"""
        return WechatArticleService()

    def create_api_service(self) -> WechatOpenApiDispatcher:
        """创建 OpenAPI 调度服务实例。"""
        return WechatOpenApiDispatcher(settings=self.settings)

    def create_marktrans_service(self) -> MarkTransService:
        """创建 MarkTrans 集成服务实例。"""
        return MarkTransService()

    def create_web_app(self):
        """创建本地 Web 控制台 Flask 应用。"""
        return create_plugin_web_app(self.settings.env_file)

    def _build_runtime_settings(self, payload: dict[str, Any] | None = None) -> WechatPluginSettings:
        """根据账号上下文和临时请求参数构造本次运行设置。"""
        payload = payload or {}
        if payload.get("account_id"):
            try:
                account_context = build_account_context(payload)
            except Exception:
                return self.settings
            return build_settings_from_account_context(account_context, base_settings=self.settings)
        return self.settings

    def login(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """执行登录流程并返回当前登录状态。"""
        payload = payload or {}
        self.settings = self._build_runtime_settings(payload)
        service = self.create_login_service()
        snapshot = service.snapshot()
        return {
            "login_mode": str(payload.get("login_mode") or "auto").strip().lower() or "auto",
            "logged_in": bool(snapshot.get("logged_in")),
            "state": snapshot,
        }

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]:
        """兼容旧接口，默认执行“发布到草稿箱”。"""
        self.settings = self._build_runtime_settings(payload)
        publisher = WechatDraftPublisher(settings=self.settings)
        result = publisher.publish_to_draft(
            article_path=str(payload.get("article_path") or "").strip(),
            article_html=str(payload.get("article_html") or "").strip(),
            article_markdown=str(payload.get("article_markdown") or "").strip(),
            article_ast=payload.get("article_ast"),
            title=str(payload.get("title") or "").strip(),
            digest=str(payload.get("digest") or "").strip(),
            thumb_image=str(payload.get("thumb_image") or "").strip(),
            mapping_template=str(payload.get("mapping_template") or "").strip(),
            attachment_directory_path=str(payload.get("attachment_directory_path") or "").strip(),
            marktrans_style_id=int(payload.get("marktrans_style_id") or 0),
        )
        return ok_result(
            result,
            code="WECHAT_DRAFT_CREATED",
            message="WeChat draft created.",
            task={"status": "success"},
            meta={"publish_mode": "draft"},
        )

    def publish_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """显式执行草稿发布。"""
        return self.publish(payload)

    def publish_one_click(self, payload: dict[str, Any]) -> dict[str, Any]:
        """执行一键发布入口，内部根据策略选择具体发布流程。"""
        self.settings = self._build_runtime_settings(payload)
        result = self.create_publish_service().publish_one_click(payload)
        return ok_result(
            result,
            code="WECHAT_ONE_CLICK_PUBLISH_SUBMITTED",
            message="WeChat one-click publish submitted.",
            task={"status": "success"},
            meta={"publish_mode": "one_click"},
        )

    def collect_metrics(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """兼容旧命名，当前主要用于配额查询。"""
        service = WechatMetricsService(settings=self.settings)
        return service.collect_metrics(payload)

    def query_api_quota(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """查询指定 OpenAPI 的调用配额。"""
        payload = payload or {}
        service = WechatMetricsService(settings=self.settings)
        return service.query_api_quota(
            cgi_paths=payload.get("cgi_paths") or [],
            from_md=str(payload.get("from_md") or "").strip(),
        )

    def call_openapi(self, payload: dict[str, Any]) -> dict[str, Any]:
        """调用统一 OpenAPI 调度入口。"""
        return self.create_api_service().call(payload)

    def transform_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        """兼容模板接口，当前内部直接复用 Markdown 转换能力。"""
        return self.transform_markdown(payload)

    def transform_markdown(self, payload: dict[str, Any]) -> dict[str, Any]:
        """把 Markdown 输入转换为 HTML / AST 结果。"""
        self.settings = self._build_runtime_settings(payload)
        publisher = WechatDraftPublisher(settings=self.settings)
        html_output, parsed_ast, active_style = publisher.build_article_html(
            article_path=str(payload.get("article_path") or "").strip(),
            article_html=str(payload.get("article_html") or "").strip(),
            article_markdown=str(payload.get("article_markdown") or "").strip(),
            article_ast=payload.get("article_ast"),
            mapping_template=str(payload.get("mapping_template") or "").strip(),
            attachment_directory_path=str(payload.get("attachment_directory_path") or "").strip(),
            marktrans_style_id=int(payload.get("marktrans_style_id") or 0),
            upload_assets_to_wechat=bool(payload.get("upload_assets_to_wechat") or False),
        )
        return {
            "html": html_output,
            "ast": parsed_ast,
            "marktrans_style_id": int((active_style or {}).get("id") or self.settings.default_marktrans_style_id or 0),
            "active_marktrans_style": active_style,
        }

    def list_articles(self, payload: dict[str, Any]) -> dict[str, Any]:
        """查询文章列表。当前为预留接口。"""
        return self.create_article_service().list_articles(payload)

    def get_article(self, article_id: str) -> dict[str, Any]:
        """查询单篇文章详情。当前为预留接口。"""
        return self.create_article_service().get_article(article_id)

    def get_article_analytics(self, article_id: str) -> dict[str, Any]:
        """查询文章运营分析数据。当前为预留接口。"""
        return self.create_article_service().get_article_analytics(article_id)

    def update_article(self, payload: dict[str, Any]) -> dict[str, Any]:
        """更新文章内容或元信息。当前为预留接口。"""
        return self.create_article_service().update_article(payload)

    def delete_article(self, article_id: str) -> dict[str, Any]:
        """删除文章。当前为预留接口。"""
        return self.create_article_service().delete_article(article_id)

    def get_publish_schema(self) -> dict[str, Any]:
        """返回发布表单字段定义。"""
        return {
            "required": [],
            "properties": {
                "article_path": {"type": "string"},
                "article_markdown": {"type": "string"},
                "article_html": {"type": "string"},
                "article_ast": {"type": "object"},
                "title": {"type": "string"},
                "digest": {"type": "string"},
                "thumb_image": {"type": "string"},
                "attachment_directory_path": {"type": "string"},
                "marktrans_style_id": {"type": "integer"},
                "publish_mode": {"type": "string"},
            },
        }

    def validate_publish_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        """执行发布前参数校验。"""
        return self.create_publish_service().validate_publish_payload(payload)

    def upload_asset(self, payload: dict[str, Any]) -> dict[str, Any]:
        """上传单个素材文件。

        # TODO: 目前素材上传仍然耦合在发布流程里，这里后续需要抽成独立入口。
        """
        # TODO: expose single-asset upload API outside the publish pipeline.
        raise NotImplementedError("TODO: upload_asset() is not implemented yet.")

    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """按模板约定创建草稿，当前直接复用草稿发布能力。"""
        return self.publish_draft(payload)

    def get_task(self, task_id: str) -> dict[str, Any]:
        """查询异步任务状态。

        # TODO: 当前尚未建立任务持久化与任务查询机制。
        """
        _ = task_id
        # TODO: add task persistence and lookup once direct publish / async publish are implemented.
        raise NotImplementedError("TODO: get_task() is not implemented yet.")

    def resolve_challenge(self, payload: dict[str, Any]) -> dict[str, Any]:
        """处理扫码、验证码、人工确认等挑战。

        # TODO: 当前尚未实现统一挑战处理流程。
        """
        _ = payload
        # TODO: add qrcode / captcha challenge resolution flow.
        raise NotImplementedError("TODO: resolve_challenge() is not implemented yet.")

    def poll_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """轮询插件运行时消息。

        当前先返回一个空队列，占位统一消息协议。
        """
        payload = payload or {}
        return {
            "ok": True,
            "messages": [],
            "next_cursor": payload.get("cursor"),
            "has_more": False,
            "queue_state": {
                "pending_count": 0,
                "working": False,
            },
        }

    def ack_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """确认插件消息。

        当前插件尚未落地统一消息队列，先返回透传确认结果。
        """
        payload = payload or {}
        message_ids = list(payload.get("message_ids") or [])
        return {
            "ok": True,
            "acknowledged_message_ids": message_ids,
            "status": str(payload.get("status") or "acknowledged").strip().lower() or "acknowledged",
        }

    def invoke_action_callback(self, payload: dict[str, Any]) -> dict[str, Any]:
        """执行消息附带的操作页面回调。

        # TODO: 后续为扫码确认、登录补配专用处理页和回调路由。
        """
        _ = payload
        raise NotImplementedError("TODO: invoke_action_callback() is not implemented yet.")


def get_plugin() -> WechatMpPlugin:
    """返回插件实例，供宿主系统加载。"""
    return WechatMpPlugin()
