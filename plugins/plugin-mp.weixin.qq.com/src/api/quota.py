from __future__ import annotations

from typing import Any

from api.client import WechatApiClient
from common.config import WechatPluginSettings, load_settings


class WechatApiQuotaService:
    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        api_client: WechatApiClient | None = None,
    ) -> None:
        """初始化微信公众号配额查询服务。"""
        self.settings = settings or load_settings()
        self.api_client = api_client or WechatApiClient(self.settings)

    def query(self, cgi_paths: list[str]) -> dict[str, Any]:
        """查询指定接口列表的配额信息。"""
        return self.api_client.query_api_quota(cgi_paths)
