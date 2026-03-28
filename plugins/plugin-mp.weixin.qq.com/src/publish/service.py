from __future__ import annotations

from typing import Any

from common.config import WechatPluginSettings, load_settings
from publish.automation import publish_by_automation
from publish.direct import publish_direct
from publish.draft import WechatDraftPublisher
from publish.preview import preview_publish
from publish.validator import validate_publish_payload


class WechatPublishService:
    """发布门面服务，统一收口草稿、正式发布和预校验能力。"""

    def __init__(self, settings: WechatPluginSettings | None = None) -> None:
        """初始化发布服务及草稿发布器。"""
        self.settings = settings or load_settings()
        self.draft_publisher = WechatDraftPublisher(settings=self.settings)

    def validate_publish_payload(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """执行发布参数校验。"""
        return validate_publish_payload(payload)

    def preview_publish(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """执行预发布检查。"""
        return preview_publish(payload)

    def publish_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """把内容发布到微信公众号草稿箱。"""
        return self.draft_publisher.publish_to_draft(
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

    def publish_direct(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """执行正式发布入口。"""
        return publish_direct(payload)

    def publish_one_click(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """执行一键发布，并根据模式选择自动化或 API 流程。"""
        payload = payload or {}
        mode = str(payload.get("publish_mode") or "").strip().lower()
        if mode == "full_automation":
            return publish_by_automation(payload)
        return self.draft_publisher.publish_one_click(**payload)


__all__ = ["WechatDraftPublisher", "WechatPublishService"]
