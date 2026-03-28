import importlib.util
from pathlib import Path

from flask import Flask, jsonify, render_template


BASE_DIR = Path(__file__).resolve().parent


def _load_module_from_path(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载模块: {file_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )

    quota_backend_module = _load_module_from_path(
        "quota_management_mock_backend",
        BASE_DIR / "tmp-backed" / "quota_management_backend.py",
    )
    quota_backend_module.register_quota_management_mock_backend(app)

    message_backend_module = _load_module_from_path(
        "message_center_mock_backend",
        BASE_DIR / "tmp-backed" / "message_center_backend.py",
    )
    message_backend_module.register_message_center_mock_backend(app)

    system_settings_backend_module = _load_module_from_path(
        "system_settings_mock_backend",
        BASE_DIR / "tmp-backed" / "system_settings_backend.py",
    )
    system_settings_backend_module.register_system_settings_mock_backend(app)

    account_backend_module = _load_module_from_path(
        "account_management_mock_backend",
        BASE_DIR / "tmp-backed" / "account_management_backend.py",
    )
    account_backend_module.register_account_management_mock_backend(app)

    plugin_backend_module = _load_module_from_path(
        "plugin_management_mock_backend",
        BASE_DIR / "tmp-backed" / "plugin_management_backend.py",
    )
    plugin_backend_module.register_plugin_management_mock_backend(app)

    overview_backend_module = _load_module_from_path(
        "global_overview_mock_backend",
        BASE_DIR / "tmp-backed" / "global_overview_backend.py",
    )
    overview_backend_module.register_global_overview_mock_backend(app)

    data_analysis_backend_module = _load_module_from_path(
        "data_analysis_mock_backend",
        BASE_DIR / "tmp-backed" / "data_analysis_mock_backend.py",
    )

    resource_repository_backend_module = _load_module_from_path(
        "resource_repository_mock_backend",
        BASE_DIR / "tmp-backed" / "resource_repository_backend.py",
    )
    resource_repository_backend_module.register_resource_repository_mock_backend(app)

    task_queue_backend_module = _load_module_from_path(
        "task_queue_mock_backend",
        BASE_DIR / "tmp-backed" / "task_queue_backend.py",
    )
    task_queue_backend_module.register_task_queue_mock_backend(app)

    @app.get("/")
    @app.get("/overview")
    def overview():
        return render_template("global_overview_shell.html", page_key="overview")

    @app.get("/analytics")
    def analytics():
        return render_template("data_analysis_page.html", page_key="analytics")

    @app.get("/accounts")
    def accounts():
        return render_template("account_management_page.html", page_key="accounts")

    @app.get("/resources")
    def resources():
        return render_template("resource_repository_page.html", page_key="resources")

    @app.get("/quotas")
    def quotas():
        return render_template("quota_management_page.html", page_key="quotas")

    @app.get("/tasks")
    def tasks():
        return render_template("task_queue_page.html", page_key="tasks")

    @app.get("/messages")
    def messages():
        return render_template("message_center_page.html", page_key="messages")

    @app.get("/plugins")
    def plugins():
        return render_template("plugin_management_page.html", page_key="plugins")

    @app.get("/settings")
    def settings():
        return render_template("system_settings_page.html", page_key="settings")

    @app.get("/partials/sidebar")
    def sidebar():
        return render_template("global_overview_sidebar.html")

    @app.get("/partials/workspace")
    def workspace():
        return render_template("global_overview_workspace.html")

    @app.get("/partials/data-analysis-workspace")
    def data_analysis_workspace():
        return render_template("data_analysis_workspace.html")

    @app.get("/partials/account-management-workspace")
    def account_management_workspace():
        return render_template("account_management_workspace.html")

    @app.get("/partials/resource-repository-workspace")
    def resource_repository_workspace():
        return render_template("resource_repository_workspace.html")

    @app.get("/partials/quota-management-workspace")
    def quota_management_workspace():
        return render_template("quota_management_workspace.html")

    @app.get("/partials/task-queue-workspace")
    def task_queue_workspace():
        return render_template("task_queue_workspace.html")

    @app.get("/partials/message-center-workspace")
    def message_center_workspace():
        return render_template("message_center_workspace.html")

    @app.get("/partials/plugin-management-workspace")
    def plugin_management_workspace():
        return render_template("plugin_management_workspace.html")

    @app.get("/partials/system-settings-workspace")
    def system_settings_workspace():
        return render_template("system_settings_workspace.html")

    @app.get("/api/mock/data-analysis")
    def api_mock_data_analysis():
        return jsonify(data_analysis_backend_module.build_data_analysis_payload())

    @app.get("/health")
    def health():
        return jsonify(
            {
                "ok": True,
                "routes": [
                    "/",
                    "/overview",
                    "/analytics",
                    "/accounts",
                    "/resources",
                    "/quotas",
                    "/tasks",
                    "/messages",
                    "/plugins",
                    "/settings",
                    "/api/mock/quotas/page-data",
                    "/api/mock/quotas/groups",
                    "/api/mock/quotas/renew",
                    "/api/mock/messages/page-data",
                    "/api/mock/messages/mark-all-read",
                    "/api/mock/messages/clear",
                    "/api/mock/accounts/page-data",
                    "/api/mock/accounts/create",
                    "/api/mock/accounts/test-connection",
                    "/api/mock/plugin-management/page-data",
                    "/partials/sidebar",
                    "/partials/workspace",
                    "/api/mock/overview/page-data",
                    "/partials/data-analysis-workspace",
                    "/partials/account-management-workspace",
                    "/partials/resource-repository-workspace",
                    "/api/mock/resource-repository/page-data",
                    "/api/mock/tasks/page-data",
                    "/partials/quota-management-workspace",
                    "/partials/task-queue-workspace",
                    "/partials/message-center-workspace",
                    "/partials/plugin-management-workspace",
                    "/partials/system-settings-workspace",
                    "/api/mock/data-analysis",
                ],
            }
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5010, debug=True)
