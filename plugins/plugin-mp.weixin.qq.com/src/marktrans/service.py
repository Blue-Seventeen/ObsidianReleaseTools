from __future__ import annotations

from typing import Any

from marktrans.integration import (
    activate_marktrans_style,
    get_active_marktrans_style,
    list_marktrans_styles,
    transform_markdown_to_html,
)


class MarkTransService:
    def list_styles(self) -> list[dict[str, Any]]:
        """列出全部 MarkTrans 风格。"""
        return list_marktrans_styles()

    def get_active_style(self) -> dict[str, Any] | None:
        """获取当前激活的 MarkTrans 风格。"""
        return get_active_marktrans_style()

    def activate_style(self, style_id: int) -> dict[str, Any]:
        """激活指定 MarkTrans 风格。"""
        return activate_marktrans_style(style_id)

    def transform_markdown(
        self,
        markdown_text: str,
        *,
        attachment_directory_path: str = "",
        style_id: int = 0,
    ) -> tuple[str, list[dict[str, Any]]]:
        """把 Markdown 转换成 HTML 与 AST。"""
        return transform_markdown_to_html(
            markdown_text,
            attachment_directory_path=attachment_directory_path,
            style_id=style_id,
        )
