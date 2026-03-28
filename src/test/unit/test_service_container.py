from __future__ import annotations

from src.main.services import PlatformServices
from src.main.web.app import create_app


def test_create_app_initializes_platform_services() -> None:
    app = create_app()
    services = app.extensions.get("platform_services")

    assert isinstance(services, PlatformServices)
    assert services.config is not None
    assert services.plugin_manager is not None
    assert services.accounts is not None
    assert services.articles is not None
    assert services.publish is not None


def test_service_container_wires_publish_to_plugin_manager() -> None:
    app = create_app()
    services = app.extensions["platform_services"]

    assert services.publish.message_bridge._plugin_provider is services.plugin_manager
