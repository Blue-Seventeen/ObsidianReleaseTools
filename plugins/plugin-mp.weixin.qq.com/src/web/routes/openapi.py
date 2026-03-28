from __future__ import annotations

from typing import TYPE_CHECKING

from api.reset import reset_api_quota
from metrics.service import WechatMetricsService

if TYPE_CHECKING:
    from web.app import WechatPluginWebConsole


def register_openapi_routes(console: "WechatPluginWebConsole") -> None:
    """注册 OpenAPI 和配额相关 HTTP 路由。"""
    app = console.app

    @app.get("/api/openapi/catalog")
    def api_openapi_catalog():
        """返回插件登记的 OpenAPI 列表。"""
        dispatcher = console._create_api_service({})
        return {"ok": True, "result": dispatcher.list_supported_apis()}, 200

    @app.post("/api/openapi/quota/query")
    @app.post("/api/metrics/quota")
    def api_metrics_quota():
        """查询指定接口的配额信息。"""
        payload = console._payload()
        settings = console._build_runtime_settings(payload)
        service = WechatMetricsService(settings=settings)
        result = service.query_api_quota(
            cgi_paths=payload.get("cgi_paths") or [],
            from_md=str(payload.get("from_md") or "").strip(),
        )
        return {"ok": True, "result": result}, 200

    @app.post("/api/openapi/call")
    def api_openapi_call():
        """调用统一 OpenAPI 调度入口。"""
        payload = console._payload()
        dispatcher = console._create_api_service(payload)
        return {"ok": True, "result": dispatcher.call(payload)}, 200

    @app.post("/api/openapi/quota/reset")
    def api_openapi_quota_reset():
        """重置 OpenAPI 配额。

        # TODO: 当前后端尚未实现真实重置逻辑，先保留接口占位。
        """
        payload = console._payload()
        return {"ok": True, "result": reset_api_quota(payload)}, 200
