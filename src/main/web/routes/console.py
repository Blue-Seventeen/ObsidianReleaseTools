from __future__ import annotations

from flask import Flask, render_template


PAGE_CONFIG = {
    "overview": {
        "title": "全局概览",
        "href": "/overview",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"></path></svg>',
    },
    "articles": {
        "title": "资源仓库",
        "href": "/articles",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path></svg>',
    },
    "accounts": {
        "title": "账号管理",
        "href": "/accounts",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z"></path></svg>',
    },
    "analytics": {
        "title": "数据分析",
        "href": "/analytics",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path></svg>',
    },
    "publish": {
        "title": "任务队列",
        "href": "/publish",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"></path></svg>',
    },
    "plugins": {
        "title": "插件中心",
        "href": "/plugins",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 10l-2 1m0 0l-2-1m2 1v2.5M20 7l-2 1m2-1l-2-1m2 1v2.5M14 4l-2-1-2 1M4 7l2-1M4 7l2 1M4 7v2.5M12 21l-2-1m2 1l2-1m-2 1v-2.5M6 18l-2-1v-2.5M18 18l2-1v-2.5"></path></svg>',
    },
    "settings": {
        "title": "系统设置",
        "href": "/settings",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path></svg>',
    },
    "messages": {
        "title": "消息中心",
        "href": "/messages",
        "icon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"></path></svg>',
    },
}
PRIMARY_NAV_KEYS = ("overview", "articles", "accounts", "analytics", "publish", "plugins", "settings")
UTILITY_NAV_KEYS = ("messages",)


def _build_nav_items(page_key: str, keys: tuple[str, ...]) -> list[dict[str, str | bool]]:
    items: list[dict[str, str | bool]] = []
    for key in keys:
        config = PAGE_CONFIG[key]
        items.append(
            {
                "key": key,
                "title": str(config["title"]),
                "href": str(config["href"]),
                "icon": str(config["icon"]),
                "is_active": key == page_key,
            }
        )
    return items


def _render_console(page_key: str, **route_params):
    return render_template(
        "console.html",
        page_key=page_key,
        page_title=PAGE_CONFIG.get(page_key, {}).get("title", "平台控制台"),
        route_params=route_params,
        primary_nav_items=_build_nav_items(page_key, PRIMARY_NAV_KEYS),
        utility_nav_items=_build_nav_items(page_key, UTILITY_NAV_KEYS),
    )


def register_console_routes(app: Flask) -> None:
    @app.get("/")
    @app.get("/overview")
    def overview_page():
        return _render_console("overview")

    @app.get("/plugins")
    def plugins_page():
        return _render_console("plugins")

    @app.get("/plugins/<plugin_id>")
    def plugin_detail_page(plugin_id: str):
        return _render_console("plugins", plugin_id=plugin_id)

    @app.get("/accounts")
    def accounts_page():
        return _render_console("accounts")

    @app.get("/accounts/<plugin_id>/<account_id>")
    def account_detail_page(plugin_id: str, account_id: str):
        return _render_console("accounts", plugin_id=plugin_id, account_id=account_id)

    @app.get("/articles")
    def articles_page():
        return _render_console("articles")

    @app.get("/articles/<article_id>")
    def article_detail_page(article_id: str):
        return _render_console("articles", article_id=article_id)

    @app.get("/publish")
    def publish_page():
        return _render_console("publish")

    @app.get("/publish/<task_id>")
    def publish_detail_page(task_id: str):
        return _render_console("publish", task_id=task_id)

    @app.get("/messages")
    def messages_page():
        return _render_console("messages")

    @app.get("/messages/<message_id>")
    def message_detail_page(message_id: str):
        return _render_console("messages", message_id=message_id)

    @app.get("/analytics")
    def analytics_page():
        return _render_console("analytics")

    @app.get("/settings")
    def settings_page():
        return _render_console("settings")
