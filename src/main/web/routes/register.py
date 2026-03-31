from __future__ import annotations

from flask import Flask

from src.main.web.routes.accounts import register_account_routes
from src.main.web.routes.analytics import register_analytics_routes
from src.main.web.routes.article_metadata import register_article_metadata_routes
from src.main.web.routes.articles import register_article_routes
from src.main.web.routes.console import register_console_routes
from src.main.web.routes.fs_monitor import register_fs_monitor_routes
from src.main.web.routes.messages import register_message_routes
from src.main.web.routes.plugins import register_plugin_routes
from src.main.web.routes.publish import register_publish_routes
from src.main.web.routes.quotas import register_quota_routes
from src.main.web.routes.settings import register_settings_routes


def register_platform_routes(app: Flask) -> None:
    """Register all platform HTTP routes.

    Route Registry:
    ==================== =======================================================
    Module               Prefix/Endpoints
    ==================== =======================================================
    Console              /, /overview, /plugins, /accounts, /articles,
                         /publish, /messages, /analytics, /settings
    Plugins              /api/plugins, /api/plugins/<plugin_id>
    Settings             /api/settings/global
    Accounts             /api/accounts, /api/accounts/<plugin_id>/<account_id>
    Articles             /api/articles, /api/articles/<article_id>,
                         /api/articles/scan, /api/articles/metadata/write
    Article Metadata     /api/articles/metadata, /api/articles/metadata/tags,
                         /api/articles/metadata/resource-type
    Publish              /api/publish/tasks, /api/publish/tasks/<task_id>
    Messages             /api/messages, /api/messages/poll, /api/messages/ack
    Analytics            /api/analytics/*, /api/overview
    Quotas               /api/quotas (reserved for future quota management)
    FS Monitor           /api/fs/monitor/*, /api/fs/directory/*, /api/fs/events/*
    ==================== =======================================================

    Args:
        app: Flask application instance
    """
    register_console_routes(app)
    register_plugin_routes(app)
    register_settings_routes(app)
    register_account_routes(app)
    register_article_routes(app)
    register_article_metadata_routes(app)
    register_publish_routes(app)
    register_message_routes(app)
    register_analytics_routes(app)
    register_quota_routes(app)
    register_fs_monitor_routes(app)
