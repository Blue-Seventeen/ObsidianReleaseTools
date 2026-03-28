from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


def list_articles(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """查询文章列表。

    # TODO: 当前尚未打通文章列表查询能力。
    """
    _ = payload or {}
    # TODO: implement article list query through OpenAPI or browser automation.
    raise TodoNotImplementedError("TODO: list_articles() is not implemented yet.")


def get_article(article_id: str) -> dict[str, Any]:
    """查询单篇文章详情。

    # TODO: 当前尚未打通单篇文章详情查询能力。
    """
    if not str(article_id).strip():
        raise ValueError("article_id is required")
    # TODO: implement single article detail query.
    raise TodoNotImplementedError("TODO: get_article() is not implemented yet.")
