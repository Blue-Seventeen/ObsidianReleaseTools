from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from publish.service import WechatDraftPublisher

if TYPE_CHECKING:
    from web.app import WechatPluginWebConsole


def register_publish_routes(console: "WechatPluginWebConsole") -> None:
    """注册发布中心相关 HTTP 路由。"""
    app = console.app

    @app.post("/api/publish/validate")
    def api_publish_validate():
        """校验发布参数。"""
        payload = console._payload()
        service = console._create_publish_service(payload)
        return {"ok": True, "result": service.validate_publish_payload(payload)}, 200

    @app.post("/api/publish/preview")
    def api_publish_preview():
        """执行预发布检查。"""
        payload = console._payload()
        service = console._create_publish_service(payload)
        return {"ok": True, "result": service.preview_publish(payload)}, 200

    @app.post("/api/publish/draft")
    def api_publish_draft():
        """把当前内容发布到草稿箱。"""
        payload = console._payload()
        service = console._create_publish_service(payload)
        return {"ok": True, "result": service.publish_draft(payload)}, 200

    @app.post("/api/publish/one-click")
    def api_publish_one_click():
        """执行一键发布入口。"""
        payload = console._payload()
        service = console._create_publish_service(payload)
        return {"ok": True, "result": service.publish_one_click(payload)}, 200

    @app.post("/api/markdown/transform")
    def api_markdown_transform():
        """执行 Markdown 到 AST / HTML 的转换。"""
        payload = console._payload()
        settings = console._build_runtime_settings(payload)
        publisher = WechatDraftPublisher(settings=settings)
        html_output, parsed_ast, active_style = publisher.build_article_html(
            article_path=str(payload.get("article_path") or "").strip(),
            article_html=str(payload.get("article_html") or "").strip(),
            article_markdown=str(payload.get("article_markdown") or "").strip(),
            article_ast=payload.get("article_ast"),
            mapping_template=str(payload.get("mapping_template") or "").strip(),
            attachment_directory_path=str(payload.get("attachment_directory_path") or "").strip(),
            marktrans_style_id=int(payload.get("marktrans_style_id") or 0),
            upload_assets_to_wechat=bool(payload.get("upload_assets_to_wechat") or False),
        )
        return {
            "ok": True,
            "result": {
                "html": html_output,
                "ast": parsed_ast,
                "marktrans_style_id": int((active_style or {}).get("id") or settings.default_marktrans_style_id or 0),
                "active_marktrans_style": active_style,
            },
        }, 200

    @app.post("/api/markdown/load")
    def api_markdown_load():
        """按文件路径读取 Markdown 内容。"""
        payload = console._payload()
        article_path = str(payload.get("article_path") or "").strip()
        if not article_path:
            raise ValueError("请先提供文章路径")

        file_path = Path(article_path)
        if not file_path.exists() or not file_path.is_file():
            raise FileNotFoundError(f"Markdown 文件不存在: {article_path}")

        return {
            "ok": True,
            "result": {
                "article_path": str(file_path),
                "article_markdown": file_path.read_text(encoding="utf-8"),
                "attachment_directory_path": str(file_path.resolve().parent),
            },
        }, 200
