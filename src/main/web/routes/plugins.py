from __future__ import annotations

from flask import Flask

from src.main.web.routes.utils import api_error, api_success, get_services


def register_plugin_routes(app: Flask) -> None:
    @app.get("/api/plugins")
    def api_list_plugins():
        services = get_services()
        return api_success(services.plugin_manager.snapshot())

    @app.post("/api/plugins/refresh")
    def api_refresh_plugins():
        services = get_services()
        return api_success(services.plugin_manager.refresh())

    @app.get("/api/plugins/<plugin_id>")
    def api_get_plugin(plugin_id: str):
        services = get_services()
        try:
            return api_success(services.plugin_manager.get_plugin_details(plugin_id))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="plugin_not_found")

    @app.post("/api/plugins/<plugin_id>/enable")
    def api_enable_plugin(plugin_id: str):
        services = get_services()
        try:
            return api_success(services.plugin_manager.enable_plugin(plugin_id))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="plugin_enable_failed")

    @app.post("/api/plugins/<plugin_id>/disable")
    def api_disable_plugin(plugin_id: str):
        services = get_services()
        try:
            return api_success(services.plugin_manager.disable_plugin(plugin_id))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="plugin_disable_failed")
