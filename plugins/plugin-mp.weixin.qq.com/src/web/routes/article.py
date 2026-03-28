from __future__ import annotations

from typing import TYPE_CHECKING

from common.errors import TodoNotImplementedError

if TYPE_CHECKING:
    from web.app import WechatPluginWebConsole


def register_article_routes(console: "WechatPluginWebConsole") -> None:
    """注册文章管理相关 HTTP 路由。"""
    app = console.app

    @app.get("/api/articles")
    def api_articles():
        """查询文章列表。"""
        service = console._create_article_service()
        return {"ok": True, "result": service.list_articles({})}, 200

    @app.get("/api/articles/<article_id>")
    def api_article_detail(article_id: str):
        """查询单篇文章详情。"""
        service = console._create_article_service()
        return {"ok": True, "result": service.get_article(article_id)}, 200

    @app.get("/api/articles/<article_id>/analytics")
    def api_article_analytics(article_id: str):
        """查询单篇文章运营分析。"""
        service = console._create_article_service()
        return {"ok": True, "result": service.get_article_analytics(article_id)}, 200

    @app.delete("/api/articles/<article_id>")
    def api_article_delete(article_id: str):
        """删除单篇文章。"""
        service = console._create_article_service()
        return {"ok": True, "result": service.delete_article(article_id)}, 200

    @app.patch("/api/articles/<article_id>")
    def api_article_update(article_id: str):
        """更新单篇文章。"""
        service = console._create_article_service()
        payload = console._payload()
        payload["article_id"] = article_id
        return {"ok": True, "result": service.update_article(payload)}, 200

    @app.get("/api/drafts")
    def api_drafts():
        """查询草稿列表。

        # TODO: 当前尚未实现草稿列表查询能力。
        """
        raise TodoNotImplementedError("TODO: draft list is not implemented yet.")

    @app.get("/api/assets")
    def api_assets():
        """查询素材列表。

        # TODO: 当前尚未实现素材列表查询能力。
        """
        raise TodoNotImplementedError("TODO: asset list is not implemented yet.")
