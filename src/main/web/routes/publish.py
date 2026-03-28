from __future__ import annotations

from flask import Flask, request

from src.main.web.routes.utils import api_error, api_success, get_json_payload, get_services


def register_publish_routes(app: Flask) -> None:
    @app.get("/api/publish/tasks")
    def api_list_publish_tasks():
        services = get_services()
        return api_success(services.publish.list_tasks())

    @app.post("/api/publish/tasks")
    def api_create_publish_task():
        services = get_services()
        payload = get_json_payload()
        try:
            return api_success(services.publish.create_publish_task(payload), status_code=201)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="publish_task_create_failed")

    @app.get("/api/publish/tasks/<task_id>")
    def api_get_publish_task(task_id: str):
        services = get_services()
        refresh = str(request.args.get("refresh") or "").strip().lower() in {"1", "true", "yes"}
        try:
            return api_success(services.publish.get_task(task_id, refresh=refresh))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="publish_task_not_found")

    @app.post("/api/publish/tasks/<task_id>/continue")
    def api_continue_publish_challenge(task_id: str):
        services = get_services()
        payload = get_json_payload()
        try:
            return api_success(services.publish.continue_challenge(task_id, payload))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="publish_task_continue_failed")

    @app.get("/api/publish/records")
    def api_list_publish_records():
        services = get_services()
        task_id = str(request.args.get("task_id") or "").strip() or None
        return api_success(services.publish.list_records(task_id=task_id))
