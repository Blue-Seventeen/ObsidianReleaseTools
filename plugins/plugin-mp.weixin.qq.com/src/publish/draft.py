from __future__ import annotations

from typing import Any

from api.client import WechatApiClient
from common.config import WechatPluginSettings, load_settings
from converter.renderers import normalize_text
from publish.transformer import WechatContentTransformer


class WechatDraftPublisher:
    """微信公众号草稿发布器。"""

    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        api_client: WechatApiClient | None = None,
    ) -> None:
        """初始化草稿发布器与内容转换器。"""
        self.settings = settings or load_settings()
        self.api_client = api_client or WechatApiClient(self.settings)
        self.transformer = WechatContentTransformer(settings=self.settings, api_client=self.api_client)

    def build_article_html(self, **kwargs):
        """对外暴露正文转换入口，内部委托给内容转换器。"""
        return self.transformer.build_article_html(**kwargs)

    def publish_to_draft(
        self,
        *,
        article_path: str = "",
        article_html: str = "",
        article_markdown: str = "",
        article_ast: Any | None = None,
        title: str = "",
        digest: str = "",
        thumb_image: str = "",
        mapping_template: str = "",
        attachment_directory_path: str = "",
        marktrans_style_id: int = 0,
    ) -> dict[str, Any]:
        """执行“上传素材 + 构造正文 + 创建草稿”的完整链路。"""
        resolved_digest = normalize_text(digest.strip() if digest else self.settings.default_article_digest)
        resolved_thumb = thumb_image.strip() if thumb_image else self.settings.default_thumb_image

        if not resolved_thumb:
            raise ValueError("请提供封面图路径 thumb_image，或者在插件配置中设置 WECHAT_THUMB_IMAGE")

        access_token = self.api_client.get_access_token()
        thumb_media_id = self.api_client.upload_thumb(access_token, resolved_thumb)

        article_content, parsed_ast, active_style = self.build_article_html(
            article_path=article_path,
            article_html=article_html,
            article_markdown=article_markdown,
            article_ast=article_ast,
            mapping_template=mapping_template,
            attachment_directory_path=attachment_directory_path,
            marktrans_style_id=marktrans_style_id,
            upload_assets_to_wechat=True,
            wechat_access_token=access_token,
        )
        resolved_title = normalize_text(self.transformer.resolve_title(title, article_path, parsed_ast or article_ast))

        draft_media_id = self.api_client.add_draft(
            access_token=access_token,
            thumb_media_id=thumb_media_id,
            title=resolved_title,
            author=normalize_text(self.settings.author),
            content=article_content,
            digest=resolved_digest,
        )

        return {
            "draft_id": draft_media_id,
            "draft_media_id": draft_media_id,
            "title": resolved_title,
            "thumb_media_id": thumb_media_id,
            "article_path": article_path,
            "parsed_ast": parsed_ast,
            "marktrans_style_id": int((active_style or {}).get("id") or self.transformer.resolve_marktrans_style_id(marktrans_style_id)),
            "active_marktrans_style": active_style,
        }

    def publish_one_click(self, **kwargs):
        """执行简化版一键发布。

        当前策略是：先创建草稿，再尝试调用 `submit_freepublish`。
        # TODO: 后续补齐扫码确认、自动化兜底、任务跟踪等完整流程。
        """
        draft_result = self.publish_to_draft(
            article_path=str(kwargs.get("article_path") or "").strip(),
            article_html=str(kwargs.get("article_html") or "").strip(),
            article_markdown=str(kwargs.get("article_markdown") or "").strip(),
            article_ast=kwargs.get("article_ast"),
            title=str(kwargs.get("title") or "").strip(),
            digest=str(kwargs.get("digest") or "").strip(),
            thumb_image=str(kwargs.get("thumb_image") or "").strip(),
            mapping_template=str(kwargs.get("mapping_template") or "").strip(),
            attachment_directory_path=str(kwargs.get("attachment_directory_path") or "").strip(),
            marktrans_style_id=int(kwargs.get("marktrans_style_id") or 0),
        )

        submit_freepublish = getattr(self.api_client, "submit_freepublish", None)
        if not callable(submit_freepublish):
            # TODO: implement the remaining one-click publish path for real platform APIs and automation fallbacks.
            raise NotImplementedError("TODO: publish_one_click() lacks submit_freepublish support in the current API client.")

        access_token = self.api_client.get_access_token()
        publish_result = submit_freepublish(
            access_token=access_token,
            media_id=str(draft_result["draft_media_id"]),
        )
        merged = dict(draft_result)
        merged.update(publish_result or {})
        return merged
