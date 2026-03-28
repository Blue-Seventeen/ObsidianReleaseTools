from __future__ import annotations

from typing import Any

from article.analytics import get_article_analytics
from article.delete import delete_article
from article.query import get_article, list_articles
from article.update import update_article


class WechatArticleService:
    def list_articles(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """查询文章列表。"""
        return list_articles(payload)

    def get_article(self, article_id: str) -> dict[str, Any]:
        """查询单篇文章详情。"""
        return get_article(article_id)

    def get_article_analytics(self, article_id: str) -> dict[str, Any]:
        """查询单篇文章的运营分析数据。"""
        return get_article_analytics(article_id)

    def update_article(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """更新文章内容或元信息。"""
        return update_article(payload)

    def delete_article(self, article_id: str, mode: str = "api") -> dict[str, Any]:
        """删除指定文章。"""
        return delete_article(article_id, mode=mode)
