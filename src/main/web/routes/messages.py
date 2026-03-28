from __future__ import annotations

from flask import Flask, request

from src.main.web.routes.utils import api_error, api_success, get_json_payload, get_services


def register_message_routes(app: Flask) -> None:
    @app.get("/api/messages")
    def api_list_messages():
        services = get_services()
        return api_success(
            services.publish.list_plugin_messages(
                plugin_id=str(request.args.get("plugin_id") or "").strip() or None,
                account_id=str(request.args.get("account_id") or "").strip() or None,
                task_id=str(request.args.get("task_id") or "").strip() or None,
                status=str(request.args.get("status") or "").strip() or None,
            )
        )

    @app.post("/api/messages/poll")
    def api_poll_messages():
        services = get_services()
        payload = get_json_payload()
        plugin_id = str(payload.get("plugin_id") or "").strip()
        if plugin_id:
            try:
                return api_success(services.publish.poll_plugin_messages(payload))
            except Exception as exc:
                return api_error(str(exc), status_code=400, code="message_poll_failed")

        results = []
        for plugin_summary in services.plugin_manager.list_plugins():
            capabilities = plugin_summary.get("capabilities") or {}
            message_queue = capabilities.get("message_queue") if isinstance(capabilities, dict) else {}
            if isinstance(message_queue, dict) and not message_queue.get("poll", False):
                continue
            try:
                results.append(
                    services.publish.poll_plugin_messages(
                        {
                            **payload,
                            "plugin_id": plugin_summary["plugin_id"],
                        }
                    )
                )
            except Exception:
                continue
        return api_success({"results": results})

    @app.post("/api/messages/ack")
    def api_ack_messages():
        services = get_services()
        payload = get_json_payload()
        try:
            return api_success(services.publish.ack_plugin_messages(payload))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="message_ack_failed")

    @app.post("/api/messages/action")
    def api_invoke_message_action():
        services = get_services()
        payload = get_json_payload()
        try:
            return api_success(services.publish.invoke_action_callback(payload))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="message_action_failed")
