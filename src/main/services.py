"""Platform-side service composition for the current MVP."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from flask import Flask

from src.main.accounts.service import AccountService
from src.main.articles.service import ArticleService
from src.main.config.service import ConfigService
from src.main.config.schema import get_resource_root
from src.main.plugin_manager.service import PluginManagerService
from src.main.publish.service import PublishService


@dataclass
class PlatformServices:
    """Container holding the current platform-side service graph."""

    config: ConfigService
    plugin_manager: PluginManagerService
    accounts: AccountService
    articles: ArticleService
    publish: PublishService


def build_platform_services(
    root_path: Path | None = None,
    *,
    config_overrides: Mapping[str, Any] | None = None,
) -> PlatformServices:
    """Build the current service graph and eagerly refresh plugin state."""

    config_service = ConfigService(root_path=root_path)
    if config_overrides:
        config_service.update_global_config(dict(config_overrides))
    global_config = config_service.get_global_config()
    resource_root = get_resource_root(root_path)

    plugin_manager = PluginManagerService(
        plugins_root=global_config.get("plugin_scan_path") or "plugins",
        cache_root=Path(global_config.get("runtime_path") or (resource_root / "runtime")).parent / "cache" / "plugin_manager",
        auto_refresh=True,
    )
    account_service = AccountService(config_service=config_service)
    article_service = ArticleService()
    publish_service = PublishService(plugin_manager)

    return PlatformServices(
        config=config_service,
        plugin_manager=plugin_manager,
        accounts=account_service,
        articles=article_service,
        publish=publish_service,
    )


def init_app_services(
    app: Flask,
    root_path: Path | None = None,
    *,
    config_overrides: Mapping[str, Any] | None = None,
) -> PlatformServices:
    """Initialize and attach shared services to the Flask app."""

    services = build_platform_services(root_path=root_path, config_overrides=config_overrides)
    app.extensions["platform_services"] = services
    return services


def get_app_services(app: Flask) -> PlatformServices:
    """Return the platform service container attached to the Flask app."""

    services = app.extensions.get("platform_services")
    if services is None:
        raise RuntimeError("Platform services have not been initialized for this Flask app.")
    return services
