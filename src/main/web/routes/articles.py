from __future__ import annotations

from pathlib import Path

from flask import Flask, request

from src.main.parser.metadata import PublishedPlatformRecord
from src.main.web.routes.utils import api_error, api_success, get_json_payload, get_services, serialize


def _resolve_article_path(current_path: str, vault_root: str | None) -> str:
    candidate = Path(current_path)
    if candidate.is_absolute():
        return str(candidate)
    if vault_root:
        return str((Path(vault_root) / candidate).resolve(strict=False))
    return str(candidate)


def register_article_routes(app: Flask) -> None:
    @app.get("/api/articles")
    def api_list_articles():
        services = get_services()
        return api_success(list(services.articles.list_articles()))

    @app.post("/api/articles/scan")
    def api_scan_articles():
        services = get_services()
        payload = get_json_payload()
        vault_path = payload.get("vault_path") or services.config.get_global_config().get("vault_path")
        if not vault_path:
            return api_error("vault_path is required to scan articles.", status_code=400, code="vault_path_required")
        try:
            return api_success(services.articles.scan_vault(vault_path))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="article_scan_failed")

    @app.post("/api/articles/rescan")
    def api_rescan_article():
        services = get_services()
        payload = get_json_payload()
        file_path = payload.get("file_path")
        if not file_path:
            return api_error("file_path is required.", status_code=400, code="file_path_required")
        try:
            return api_success(services.articles.scan_file(file_path, vault_root=payload.get("vault_root")))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="article_rescan_failed")

    @app.get("/api/articles/by-path")
    def api_get_article_by_path():
        services = get_services()
        path = str(request.args.get("path") or "").strip()
        if not path:
            return api_error("path is required.", status_code=400, code="path_required")
        article = services.articles.get_article_by_path(path)
        if article is None:
            return api_error("article was not found.", status_code=404, code="article_not_found")
        return api_success(article)

    @app.get("/api/articles/<article_id>")
    def api_get_article(article_id: str):
        services = get_services()
        article = services.articles.get_article_by_id(article_id)
        if article is None:
            return api_error("article was not found.", status_code=404, code="article_not_found")

        vault_root = services.config.get_global_config().get("vault_path")
        file_path = _resolve_article_path(article.current_path, vault_root)
        metadata = None
        try:
            metadata = services.articles.get_metadata_block(file_path)
        except Exception:
            metadata = None

        return api_success(
            {
                "article": article,
                "paths": services.articles.list_article_paths(article_id),
                "metadata": metadata,
                "content_updated": services.articles.detect_content_updated(file_path),
            }
        )

    @app.get("/api/articles/<article_id>/paths")
    def api_get_article_paths(article_id: str):
        services = get_services()
        return api_success(list(services.articles.list_article_paths(article_id)))

    @app.get("/api/articles/content-updated")
    def api_article_content_updated():
        services = get_services()
        file_path = str(request.args.get("path") or "").strip()
        if not file_path:
            return api_error("path is required.", status_code=400, code="path_required")
        try:
            vault_root = services.config.get_global_config().get("vault_path")
            resolved_path = _resolve_article_path(file_path, vault_root)
            return api_success({"path": file_path, "resolved_path": resolved_path, "content_updated": services.articles.detect_content_updated(resolved_path)})
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="article_content_check_failed")

    @app.post("/api/articles/metadata/write")
    def api_write_article_metadata():
        services = get_services()
        payload = get_json_payload()
        file_path = payload.get("file_path")
        if not file_path:
            return api_error("file_path is required.", status_code=400, code="file_path_required")

        published_platforms_payload = payload.get("published_platforms")
        if isinstance(published_platforms_payload, list):
            published_platforms = tuple(
                PublishedPlatformRecord.from_dict(item)
                for item in published_platforms_payload
                if isinstance(item, dict)
            )
        else:
            published_platforms = None

        try:
            metadata = services.articles.write_metadata_block_back_to_file(
                file_path=file_path,
                vault_root=payload.get("vault_root"),
                article_id=payload.get("article_id"),
                published_platforms=published_platforms,
                marker_name=payload.get("marker_name"),
            )
            article = None
            if metadata.article_id:
                article = services.articles.get_article_by_id(metadata.article_id)
            if article is None:
                article = services.articles.get_article_by_path(str(file_path))
            return api_success({"metadata": serialize(metadata), "article": article})
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="article_metadata_write_failed")
