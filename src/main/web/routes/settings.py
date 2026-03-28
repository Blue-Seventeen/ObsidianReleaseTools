from __future__ import annotations

from flask import Flask

from src.main.web.routes.utils import api_error, api_success, get_json_payload, get_services


def register_settings_routes(app: Flask) -> None:
    @app.get("/api/settings/global")
    def api_get_global_settings():
        services = get_services()
        return api_success(services.config.get_global_config())

    @app.post("/api/settings/global")
    def api_update_global_settings():
        services = get_services()
        payload = get_json_payload()
        try:
            return api_success(services.config.update_global_config(payload))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="settings_update_failed")

    @app.get("/api/settings/plugins/<plugin_id>")
    def api_get_plugin_settings(plugin_id: str):
        services = get_services()
        try:
            return api_success(
                {
                    "plugin_id": plugin_id,
                    "config": services.config.get_plugin_config(plugin_id),
                    "schema": services.plugin_manager.get_config_schema(plugin_id),
                }
            )
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="plugin_settings_not_found")

    @app.post("/api/settings/plugins/<plugin_id>")
    def api_update_plugin_settings(plugin_id: str):
        services = get_services()
        payload = get_json_payload()
        try:
            updated = services.config.update_plugin_config(plugin_id, payload)
            return api_success({"plugin_id": plugin_id, "config": updated})
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="plugin_settings_update_failed")
