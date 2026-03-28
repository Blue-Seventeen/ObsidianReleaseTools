from __future__ import annotations

from typing import Any

from api.client import WechatApiClient
from api.registry import WECHAT_OPENAPI_REGISTRY
from common.config import WechatPluginSettings, load_settings
from common.errors import TodoNotImplementedError


class WechatOpenApiDispatcher:
    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        api_client: WechatApiClient | None = None,
    ) -> None:
        """初始化通用 OpenAPI 调度器。"""
        self.settings = settings or load_settings()
        self.api_client = api_client or WechatApiClient(self.settings)

    def list_supported_apis(self) -> list[dict[str, str]]:
        """返回插件当前登记的 API 列表。"""
        return list(WECHAT_OPENAPI_REGISTRY)

    def call(self, payload: dict[str, Any]) -> dict[str, Any]:
        """根据 `cgi_path` 调用通用 OpenAPI 入口。

        # TODO: 当前仅实现少量接口分发，后续需扩展成完整调度器。
        """
        cgi_path = str(payload.get("cgi_path") or "").strip()
        if not cgi_path:
            raise ValueError("cgi_path is required")

        if cgi_path == "/cgi-bin/openapi/quota/get":
            return self.api_client.query_api_quota([str(payload.get("quota_target") or "/cgi-bin/token").strip()])

        # TODO: add general-purpose OpenAPI dispatch routing for more endpoints.
        raise TodoNotImplementedError(f"TODO: generic OpenAPI dispatch is not implemented for {cgi_path}.")
