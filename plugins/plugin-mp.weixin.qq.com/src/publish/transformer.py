from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from api.client import WechatApiClient
from common.config import WechatPluginSettings, load_settings
from converter.renderers import normalize_text
from marktrans.integration import (
    get_active_marktrans_style,
    normalize_marktrans_ast,
    parse_markdown_file_to_ast,
    parse_markdown_to_ast,
    translate_marktrans_ast,
)
from publish.assets import WechatArticleAssetProcessor


class WechatContentTransformer:
    """把本地文章内容转换成可发布的微信公众号正文。"""

    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        api_client: WechatApiClient | None = None,
    ) -> None:
        """初始化转换器与可选的 API 客户端。"""
        self.settings = settings or load_settings()
        self.api_client = api_client or WechatApiClient(self.settings)

    def extract_marktrans_title(self, article_ast: Any | None) -> str:
        """从 MarkTrans AST 中提取文章标题。"""
        if article_ast is None:
            return ""

        if isinstance(article_ast, dict):
            title = str(article_ast.get("title") or "").strip()
            if title:
                return title

        try:
            normalized_ast = normalize_marktrans_ast(article_ast)
        except Exception:
            return ""

        if not normalized_ast:
            return ""

        for token in normalized_ast:
            if not isinstance(token, dict):
                continue
            if str(token.get("type") or "") != "heading":
                continue
            if int(token.get("depth") or token.get("level") or 0) != 1:
                continue
            title = str(token.get("text") or "").strip()
            if title:
                return title

        for token in normalized_ast:
            if not isinstance(token, dict):
                continue
            fallback_text = str(token.get("text") or "").strip()
            if fallback_text:
                return fallback_text

        return ""

    def resolve_marktrans_style_id(self, marktrans_style_id: int = 0) -> int:
        """解析本次转换要使用的 MarkTrans 风格 ID。"""
        if int(marktrans_style_id or 0) > 0:
            return int(marktrans_style_id)
        if int(self.settings.default_marktrans_style_id or 0) > 0:
            return int(self.settings.default_marktrans_style_id)
        return 0

    def resolve_title(self, title: str, article_path: str, article_ast: Any | None) -> str:
        """按优先级解析最终标题。"""
        if title.strip():
            return title.strip()

        ast_title = self.extract_marktrans_title(article_ast)
        if ast_title:
            return ast_title

        if article_path:
            return Path(article_path).stem

        return "Untitled"

    def create_asset_processor(
        self,
        *,
        upload_assets_to_wechat: bool,
        wechat_access_token: str,
        attachment_directory_path: str,
        article_path: str,
    ) -> WechatArticleAssetProcessor | None:
        """按需创建微信素材处理器。"""
        if not upload_assets_to_wechat:
            return None

        resolved_access_token = wechat_access_token.strip() or self.api_client.get_access_token()
        return WechatArticleAssetProcessor(
            api_client=self.api_client,
            access_token=resolved_access_token,
            attachment_directory_path=attachment_directory_path,
            article_path=article_path,
        )

    def rewrite_ast_assets(
        self,
        article_ast: list[dict[str, Any]] | None,
        *,
        asset_processor: WechatArticleAssetProcessor | None,
    ) -> list[dict[str, Any]] | None:
        """重写 AST 中的图片与嵌入资源地址。"""
        if not article_ast or asset_processor is None:
            return article_ast
        return asset_processor.rewrite_ast(article_ast)

    def build_article_html(
        self,
        *,
        article_path: str = "",
        article_html: str = "",
        article_markdown: str = "",
        article_ast: Any | None = None,
        mapping_template: str = "",
        attachment_directory_path: str = "",
        marktrans_style_id: int = 0,
        upload_assets_to_wechat: bool = False,
        wechat_access_token: str = "",
    ) -> tuple[str, list[dict[str, Any]] | None, dict[str, Any] | None]:
        """把输入内容转换为最终 HTML，并返回 AST 与当前激活样式。"""
        _ = mapping_template
        html_content = ""
        parsed_ast: list[dict[str, Any]] | None = None
        resolved_attachment_dir = (
            attachment_directory_path.strip() if attachment_directory_path else self.settings.attachment_directory_path
        )
        resolved_style_id = self.resolve_marktrans_style_id(marktrans_style_id)
        asset_processor = self.create_asset_processor(
            upload_assets_to_wechat=upload_assets_to_wechat,
            wechat_access_token=wechat_access_token,
            attachment_directory_path=resolved_attachment_dir,
            article_path=article_path,
        )

        # TODO: re-enable explicit article_html and article_ast flows after they are fully normalized and tested.
        if article_markdown.strip():
            parsed_ast = parse_markdown_to_ast(
                article_markdown,
                attachment_directory_path=resolved_attachment_dir or (str(Path(article_path).parent) if article_path else ""),
            )
            parsed_ast = self.rewrite_ast_assets(parsed_ast, asset_processor=asset_processor)
            html_content = translate_marktrans_ast(parsed_ast, style_id=resolved_style_id)
        elif article_path:
            suffix = Path(article_path).suffix.lower()
            if suffix in {".html", ".htm"}:
                raise ValueError("不再支持 HTML 文件路径输入，请改为传入 article_markdown 或 article_html。")
            else:
                parsed_ast = parse_markdown_file_to_ast(
                    article_path,
                    attachment_directory_path=resolved_attachment_dir,
                )
                parsed_ast = self.rewrite_ast_assets(parsed_ast, asset_processor=asset_processor)
                html_content = translate_marktrans_ast(parsed_ast, style_id=resolved_style_id)
        else:
            raise ValueError("缺少文章内容，请提供 article_html、article_markdown、article_ast 或 article_path")

        html_content = self.resolve_local_images(
            html_content,
            attachment_directory_path=resolved_attachment_dir,
            article_path=article_path,
        )

        active_style = get_active_marktrans_style()
        return normalize_text(html_content), parsed_ast, active_style

    def resolve_local_images(
        self,
        html_content: str,
        *,
        attachment_directory_path: str = "",
        article_path: str = "",
    ) -> str:
        """把 HTML 中的本地图片路径尽量转换成绝对路径。"""
        image_pattern = re.compile(r'(<img\b[^>]*\bsrc=")([^"]+)(")', re.IGNORECASE)

        def replace_match(match: re.Match[str]) -> str:
            prefix, src, suffix = match.groups()
            source = src.strip()
            if source.startswith(("http://", "https://", "data:")):
                return match.group(0)

            source_path = Path(source)
            candidates: list[Path] = []
            if attachment_directory_path:
                attachment_dir = Path(attachment_directory_path)
                candidates.append(attachment_dir / source)
                candidates.append(attachment_dir / source_path.name)
            if article_path:
                candidates.append(Path(article_path).resolve().parent / source)
            candidates.append(source_path)

            for candidate in candidates:
                if candidate.exists() and candidate.is_file():
                    return f'{prefix}{candidate.resolve()}{suffix}'
            return match.group(0)

        return image_pattern.sub(replace_match, html_content)
