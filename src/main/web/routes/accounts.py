from __future__ import annotations

from flask import Flask, request

from src.main.web.routes.utils import api_error, api_success, get_json_payload, get_services


def register_account_routes(app: Flask) -> None:
    @app.get("/api/accounts")
    def api_list_accounts():
        services = get_services()
        plugin_id = str(request.args.get("plugin_id") or "").strip()
        try:
            if plugin_id:
                return api_success(services.accounts.list_accounts_by_plugin(plugin_id))
            return api_success(services.accounts.list_all_accounts())
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_list_failed")

    @app.post("/api/accounts")
    def api_upsert_account():
        services = get_services()
        payload = get_json_payload()
        try:
            record = services.accounts.upsert_account(
                payload.get("plugin_id", ""),
                payload.get("account_id", ""),
                display_name=payload.get("display_name"),
                is_default=payload.get("is_default"),
                config=payload.get("config"),
                credentials=payload.get("credentials"),
                session_summary=payload.get("session_summary"),
            )
            return api_success(record, status_code=201)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_upsert_failed")

    @app.get("/api/accounts/<plugin_id>/<account_id>")
    def api_get_account(plugin_id: str, account_id: str):
        services = get_services()
        try:
            return api_success(services.accounts.get_account(plugin_id, account_id))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="account_not_found")

    @app.delete("/api/accounts/<plugin_id>/<account_id>")
    def api_delete_account(plugin_id: str, account_id: str):
        services = get_services()
        try:
            return api_success(services.accounts.delete_account(plugin_id, account_id))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="account_delete_failed")

    @app.post("/api/accounts/<plugin_id>/<account_id>/activate")
    def api_activate_account(plugin_id: str, account_id: str):
        services = get_services()
        payload = get_json_payload()
        try:
            plugin = services.plugin_manager.get_plugin(plugin_id)
            result = services.accounts.activate_account(
                plugin_id,
                account_id,
                plugin=plugin,
                overrides=payload.get("overrides"),
            )
            return api_success(result)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_activate_failed")

    @app.post("/api/accounts/<plugin_id>/<account_id>/default")
    def api_set_default_account(plugin_id: str, account_id: str):
        services = get_services()
        try:
            return api_success(services.accounts.set_default_account(plugin_id, account_id))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_default_failed")

    @app.post("/api/accounts/<plugin_id>/<account_id>/session-refresh")
    def api_refresh_session_summary(plugin_id: str, account_id: str):
        services = get_services()
        payload = get_json_payload()
        try:
            plugin = services.plugin_manager.get_plugin(plugin_id)
            result = services.accounts.update_session_summary(
                plugin_id,
                account_id,
                session_summary=payload.get("session_summary"),
                plugin=plugin,
            )
            return api_success(result)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_session_refresh_failed")
