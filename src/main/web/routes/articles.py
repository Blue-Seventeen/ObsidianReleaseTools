"""
Resource Repository API Implementation

Provides page data for the resource repository page.
Frozen at P4-L3 contract.

Also provides real article management API endpoints.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask, request

from src.main.web.routes.utils import (
    api_error,
    api_success,
    get_json_payload,
    get_services,
    handle_route_errors,
)


def register_article_routes(app: Flask) -> None:
    """Register resource repository page routes."""

    # ========== Mock API (for frontend development) ==========

    @app.get("/api/mock/resource-repository/page-data")
    @app.get("/api/resource-repository/page-data")
    def get_resource_repository_page_data():
        """Get resource repository page data matching V1 contract."""
        # Return V1 snapshot-compliant data
        return api_success({
            "__comment": "V1 snapshot for resource repository page. Frozen at P4-L3.",
            "page": {
                "title": "资源仓库",
                "description": "管理和同步 Markdown 资源文件",
                "autoSync": {
                    "enabled": False,
                    "enabledLabel": "自动同步已开启",
                    "disabledLabel": "自动同步已关闭"
                },
                "repositoryCards": [
                    {
                        "path": "/Users/user/Obsidian/Published",
                        "name": "已发布文章",
                        "type": "published"
                    },
                    {
                        "path": "/Users/user/Obsidian/Assets",
                        "name": "资源素材",
                        "type": "assets"
                    }
                ]
            },
            "directoryBrowser": {
                "rootLabel": "根目录",
                "currentPath": "",
                "nodes": [
                    {
                        "path": "",
                        "name": "根目录",
                        "settingsKey": "__root__",
                        "childFolders": [
                            {
                                "path": "技术文章",
                                "name": "技术文章",
                                "count": 12,
                                "tone": "accent",
                                "icon": "folder",
                                "settingsKey": "技术文章"
                            },
                            {
                                "path": "生活随笔",
                                "name": "生活随笔",
                                "count": 8,
                                "tone": "success",
                                "icon": "published",
                                "settingsKey": "生活随笔"
                            }
                        ],
                        "fileIds": ["file-001", "file-002"]
                    },
                    {
                        "path": "__drafts__",
                        "name": "草稿箱",
                        "settingsKey": "__drafts__",
                        "childFolders": [],
                        "fileIds": []
                    },
                    {
                        "path": "__published__",
                        "name": "已发布",
                        "settingsKey": "__published__",
                        "childFolders": [],
                        "fileIds": ["file-001"]
                    },
                    {
                        "path": "__deleted__",
                        "name": "已删除",
                        "settingsKey": "__deleted__",
                        "childFolders": [],
                        "fileIds": []
                    }
                ]
            },
            "pinnedFolders": {
                "items": [
                    {
                        "path": "__drafts__",
                        "name": "草稿箱",
                        "count": 8,
                        "tone": "accent",
                        "icon": "draft",
                        "badge": "平台",
                        "settingsKey": "__drafts__"
                    },
                    {
                        "path": "__published__",
                        "name": "已发布",
                        "count": 312,
                        "tone": "success",
                        "icon": "published",
                        "settingsKey": "__published__"
                    },
                    {
                        "path": "__deleted__",
                        "name": "已删除",
                        "count": 5,
                        "tone": "red",
                        "icon": "trash",
                        "settingsKey": "__deleted__"
                    }
                ]
            },
            "filesPanel": {
                "emptyText": "当前目录下没有找到文件",
                "filters": {
                    "categories": [
                        {"id": "all", "label": "全部分类"},
                        {"id": "tech", "label": "技术"},
                        {"id": "life", "label": "生活"}
                    ],
                    "properties": [
                        {"id": "all", "label": "全部属性"},
                        {"id": "public", "label": "公开"},
                        {"id": "private", "label": "私密"}
                    ],
                    "statuses": [
                        {"id": "all", "label": "全部状态"},
                        {"id": "published", "label": "已发布"},
                        {"id": "pending", "label": "待同步"},
                        {"id": "draft", "label": "草稿"}
                    ]
                }
            },
            "files": [
                {
                    "id": "file-001",
                    "name": "Python入门指南.md",
                    "summary": "从零开始学习 Python 编程语言",
                    "category": "tech",
                    "categoryId": "tech",
                    "categoryLabel": "技术",
                    "property": "public",
                    "propertyLabel": "公开",
                    "propertyTone": "green",
                    "visibility": "public",
                    "visibilityLabel": "公开",
                    "visibilityTone": "cyan",
                    "status": "published",
                    "statusLabel": "已发布",
                    "statusTone": "green",
                    "isLatest": True,
                    "needsSync": False,
                    "tags": ["Python", "编程", "入门"],
                    "size": "15.2",
                    "wordCount": 3580,
                    "createdAt": "2024-01-15 10:30:00",
                    "updatedAt": "2024-01-20 14:45:00",
                    "platformTargets": [
                        {
                            "platform": "微信公众号",
                            "account": "我的公众号",
                            "status": "published",
                            "statusLabel": "已发布",
                            "tone": "green"
                        },
                        {
                            "platform": "知乎专栏",
                            "account": "技术专栏",
                            "status": "pending",
                            "statusLabel": "待同步",
                            "tone": "yellow"
                        }
                    ],
                    "preview": {
                        "title": "Python入门指南",
                        "lastUpdated": "2024-01-20",
                        "contentLines": [
                            "Python 是一种高级编程语言...",
                            "本指南将带你从零开始...",
                            "第一课：环境搭建"
                        ],
                        "quickActions": [
                            {"id": "edit", "label": "编辑"},
                            {"id": "copy", "label": "复制"},
                            {"id": "export", "label": "导出"},
                            {"id": "upload", "label": "发布"}
                        ]
                    },
                    "history": [
                        {
                            "action": "发布到知乎",
                            "account": "技术专栏",
                            "result": "成功",
                            "time": "2小时前",
                            "tone": "green"
                        },
                        {
                            "action": "本地编辑",
                            "result": "已保存",
                            "time": "1天前",
                            "tone": "gray"
                        }
                    ]
                }
            ],
            "tagsPanel": {
                "tags": [
                    {"id": "tag-001", "name": "Python", "tone": "primary"},
                    {"id": "tag-002", "name": "编程", "tone": "cyan"},
                    {"id": "tag-003", "name": "生活", "tone": "green"}
                ]
            },
            "foldersPanel": {
                "settings": {
                    "__root__": {
                        "cover": "",
                        "prefix": "",
                        "suffix": "",
                        "categoryIds": [],
                        "applyToSubfolders": False
                    },
                    "__drafts__": {
                        "cover": "",
                        "prefix": "",
                        "suffix": "",
                        "categoryIds": [],
                        "applyToSubfolders": False
                    },
                    "__published__": {
                        "cover": "",
                        "prefix": "",
                        "suffix": "",
                        "categoryIds": [],
                        "applyToSubfolders": False
                    },
                    "__deleted__": {
                        "cover": "",
                        "prefix": "",
                        "suffix": "",
                        "categoryIds": [],
                        "applyToSubfolders": False
                    }
                }
            },
            "folderSettingsModal": {
                "categoryOptions": [
                    {"id": "tech", "label": "技术"},
                    {"id": "life", "label": "生活"}
                ]
            },
            "notifications": {
                "syncSuccess": "仓库同步成功",
                "autoSyncOn": "自动同步已开启",
                "autoSyncOff": "自动同步已关闭",
                "folderSettingsSaved": "「{name}」文件夹设置已保存",
                "selectFileFirst": "请先选择要发布的文件",
                "batchPublishSuccess": "已开始批量发布任务",
                "quickActionPrefix": "已触发操作：",
                "privatePublishSuccess": "私密资源发布成功"
            },
            "meta": {
                "frozenAt": "P4-L3",
                "schemaVersion": "1.0.0"
            }
        })

    # ========== Real API (consumes ArticleService) ==========

    @app.get("/api/articles")
    @handle_route_errors(
        default_error_code="articles_list_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def list_articles():
        """Get list of all articles.

        Query Parameters:
            limit: Maximum number of articles to return (optional)
            offset: Number of articles to skip (optional)

        Returns:
            List of article records with metadata
        """
        services = get_services()
        article_service = services.articles

        limit = request.args.get("limit", type=int)
        offset = request.args.get("offset", type=int, default=0)

        articles = article_service.list_articles()

        # Apply pagination if specified
        if limit is not None:
            articles = articles[offset : offset + limit]
        elif offset > 0:
            articles = articles[offset:]

        # Return array directly for test compatibility
        return api_success(articles)

    @app.get("/api/articles/<article_id>")
    @handle_route_errors(
        default_error_code="article_get_error",
        exception_map={
            ValueError: ("invalid_article_id", 400),
            KeyError: ("article_not_found", 404),
            RuntimeError: ("service_error", 500),
        },
    )
    def get_article_by_id(article_id: str):
        """Get a specific article by ID.

        Args:
            article_id: Unique article identifier

        Returns:
            Article record with full metadata
        """
        services = get_services()
        article_service = services.articles

        article = article_service.get_article_by_id(article_id)
        if article is None:
            return api_error(f"Article '{article_id}' not found", code="article_not_found", status_code=404)

        return api_success({"article": article})

    @app.post("/api/articles/scan")
    @handle_route_errors(
        default_error_code="article_scan_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            FileNotFoundError: ("path_not_found", 404),
            RuntimeError: ("service_error", 500),
        },
    )
    def scan_articles():
        """Scan articles from vault.

        Request Body:
            vault_root: Root path of the vault to scan (preferred)
            vault_path: Alias for vault_root (for backward compatibility)
            file_path: Optional specific file path to scan

        Returns:
            Scan report with discovered articles
        """
        payload = get_json_payload()
        services = get_services()
        article_service = services.articles

        # Support both vault_root and vault_path for backward compatibility
        vault_root = payload.get("vault_root") or payload.get("vault_path")
        file_path = payload.get("file_path")

        if not vault_root and not file_path:
            return api_error("Either vault_root (or vault_path) or file_path is required", code="missing_path")

        if file_path:
            # Scan single file
            result = article_service.scan_file(
                file_path=Path(file_path),
                vault_root=Path(vault_root) if vault_root else None,
            )
            return api_success({
                "type": "file",
                "article": result,
            })

        # Scan entire vault
        result = article_service.scan_vault(vault_root=Path(vault_root))
        # Return scan report with both type and expanded fields for test compatibility
        response_data = {
            "type": "vault",
            "scan_report": result,
        }
        # Expand scan_report fields for test compatibility
        if hasattr(result, 'scanned_count'):
            response_data["scanned_count"] = result.scanned_count
        if hasattr(result, 'tracked_count'):
            response_data["tracked_count"] = result.tracked_count
        if hasattr(result, 'untracked_count'):
            response_data["untracked_count"] = result.untracked_count
        return api_success(response_data)

    @app.post("/api/articles/metadata/write")
    @handle_route_errors(
        default_error_code="metadata_write_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            FileNotFoundError: ("file_not_found", 404),
            RuntimeError: ("service_error", 500),
        },
    )
    def write_article_metadata():
        """Write metadata block to article file.

        Request Body:
            file_path: Path to the article file
            vault_root: Optional root path of the vault
            article_id: Optional article ID to embed
            published_platforms: Optional list of published platform records
            marker_name: Optional metadata marker name

        Returns:
            Updated metadata block
        """
        payload = get_json_payload()
        services = get_services()
        article_service = services.articles

        file_path = payload.get("file_path")
        if not file_path:
            return api_error("file_path is required", code="missing_file_path")

        vault_root = payload.get("vault_root")
        article_id = payload.get("article_id")

        # Parse published_platforms from payload
        published_platforms_raw = payload.get("published_platforms")
        published_platforms = None
        if published_platforms_raw:
            from src.main.parser.metadata import PublishedPlatformRecord
            published_platforms = tuple(
                PublishedPlatformRecord(**p) for p in published_platforms_raw
            )

        marker_name = payload.get("marker_name")

        result = article_service.write_metadata_block_back_to_file(
            file_path=Path(file_path),
            vault_root=Path(vault_root) if vault_root else None,
            article_id=article_id,
            published_platforms=published_platforms,
            marker_name=marker_name,
        )

        # Scan the file to get the updated ArticleRecord
        article = article_service.scan_file(
            file_path=Path(file_path),
            vault_root=Path(vault_root) if vault_root else None,
        )

        return api_success({
            "article": article,
            "message": "Metadata written successfully",
        })

    # ========== Resource Repository Configuration ==========

    @app.get("/api/resource-repository/config")
    def get_resource_repository_config():
        """Get resource repository configuration."""
        services = get_services()
        try:
            config = services.config.get_resource_repository_config()
            return api_success(config)
        except Exception as exc:
            return api_error(str(exc), status_code=500, code="config_read_failed")

    @app.post("/api/resource-repository/config")
    def update_resource_repository_config():
        """Update resource repository configuration.

        Request Body:
            repository: Repository configuration section
                - default_open_directory: Default directory to open
                - last_open_directory: Last opened directory path
                - asset_directory: Asset resources directory path

        Returns:
            Updated configuration
        """
        services = get_services()
        payload = get_json_payload()

        try:
            updated = services.config.update_resource_repository_config(payload)
            return api_success({
                "config": updated,
                "message": "配置已保存"
            })
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="config_update_failed")
