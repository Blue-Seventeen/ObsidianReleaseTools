from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from api.client import WechatApiClient
from api.quota import WechatApiQuotaService
from common.config import WechatPluginSettings, load_settings


def extract_cgi_paths_from_markdown(markdown_file: str) -> list[str]:
    """从 Markdown 文档中提取可能的 CGI 路径。"""
    text = Path(markdown_file).read_text(encoding="utf-8")
    allowed_prefixes = (
        "/cgi-bin/",
        "/datacube/",
        "/customservice/",
        "/cv/",
        "/wxa/",
        "/channels/",
        "/cityservice/",
    )
    seen: set[str] = set()
    result: list[str] = []

    for path in re.findall(r"/[A-Za-z0-9][A-Za-z0-9/_-]*", text):
        if not path.startswith(allowed_prefixes):
            continue
        if path not in seen:
            seen.add(path)
            result.append(path)
    return result


class WechatMetricsService:
    """Compatibility wrapper for legacy metrics naming.

    Internally this service now focuses on API quota only. Article analytics
    should move into article/analytics.py.
    """

    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        api_client: WechatApiClient | None = None,
    ) -> None:
        """初始化旧 metrics 兼容服务。"""
        self.settings = settings or load_settings()
        self.api_client = api_client or WechatApiClient(self.settings)
        self.quota_service = WechatApiQuotaService(settings=self.settings, api_client=self.api_client)

    def query_api_quota(self, cgi_paths: list[str] | None = None, from_md: str = "") -> dict[str, Any]:
        """查询一组 CGI 路径的配额信息。"""
        paths = [path.strip() for path in (cgi_paths or []) if path and path.strip()]
        if from_md:
            paths.extend(extract_cgi_paths_from_markdown(from_md))
        if not paths:
            paths = ["/cgi-bin/token"]

        deduped: list[str] = []
        seen: set[str] = set()
        for path in paths:
            if path not in seen:
                seen.add(path)
                deduped.append(path)

        return self.quota_service.query(deduped)

    def collect_metrics(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """兼容旧 metrics 命名，当前只提供 API 配额查询。"""
        payload = payload or {}
        mode = str(payload.get("mode", "api_quota")).strip().lower()

        if mode == "api_quota":
            return {
                "mode": "api_quota",
                "result": self.query_api_quota(
                    cgi_paths=payload.get("cgi_paths") or [],
                    from_md=str(payload.get("from_md") or "").strip(),
                ),
            }

        # TODO: move article analytics collection into article/analytics.py and expose a dedicated service.
        raise NotImplementedError(
            "微信公众号文章阅读量、点赞量、评论量等运营分析尚未完成接口化，目前仅支持 API 配额查询。"
        )
