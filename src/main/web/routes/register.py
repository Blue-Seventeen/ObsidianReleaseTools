from __future__ import annotations

from flask import Flask

from src.main.web.routes.accounts import register_account_routes
from src.main.web.routes.analytics import register_analytics_routes
from src.main.web.routes.articles import register_article_routes
from src.main.web.routes.console import register_console_routes
from src.main.web.routes.messages import register_message_routes
from src.main.web.routes.plugins import register_plugin_routes
from src.main.web.routes.publish import register_publish_routes
from src.main.web.routes.settings import register_settings_routes


def register_platform_routes(app: Flask) -> None:
    register_console_routes(app)
    register_plugin_routes(app)
    register_settings_routes(app)
    register_account_routes(app)
    register_article_routes(app)
    register_publish_routes(app)
    register_message_routes(app)
    register_analytics_routes(app)
