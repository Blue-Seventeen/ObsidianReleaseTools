from __future__ import annotations

from typing import Any


def validate_publish_payload(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """校验发布请求是否至少包含一种可用正文输入。"""
    payload = payload or {}
    has_content = any(
        str(payload.get(key) or "").strip()
        for key in ("article_path", "article_markdown", "article_html")
    ) or payload.get("article_ast") is not None

    if not has_content:
        raise ValueError("请提供 article_path、article_markdown、article_html 或 article_ast 中的任意一种内容输入。")

    return {
        "has_content": has_content,
        "has_thumb_image": bool(str(payload.get("thumb_image") or "").strip()),
        "marktrans_style_id": int(payload.get("marktrans_style_id") or 0),
    }
