from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from src.main.plugin_manager.message_bridge import PluginMessageStore
from src.main.publish.db_repository import PublishDBRepository
from src.main.publish.message_store import PluginMessageDBStore
from src.main.publish.repository import PublishRepository
from src.main.publish.service import PublishService
from src.main.web.app import create_app


REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture()
def app(tmp_path: Path):
    """Create a test app with temporary paths.

    This fixture patches the repo context selector to avoid the
    "No valid active repository context available" error during
    service initialization. The publish service repository is
    created with a temporary runtime.db path.
    """
    # Create a temporary runtime db path
    runtime_db_path = tmp_path / "runtime" / "runtime.db"
    runtime_db_path.parent.mkdir(parents=True, exist_ok=True)

    # Patch the repo context selector to return a valid path
    # We need to patch at both import locations (db_repository and message_store)
    with patch("src.main.publish.db_repository.get_selector") as mock_db_selector, \
         patch("src.main.publish.message_store.get_selector") as mock_msg_selector:

        mock_db_selector.return_value.get_runtime_db_path.return_value = str(runtime_db_path)
        mock_msg_selector.return_value.get_runtime_db_path.return_value = str(runtime_db_path)

        yield create_app(
            root_path=tmp_path,
            service_config_overrides={
                "plugin_scan_path": str(REPO_ROOT / "plugins"),
            },
            testing=True,
        )


def test_console_shell_and_plugin_routes(app) -> None:
    client = app.test_client()

    page = client.get("/")
    plugins = client.get("/api/plugins")
    wechat_plugin = client.get("/api/plugins/plugin-mp.weixin.qq.com")

    assert page.status_code == 200
    assert "<title>Obsidian Publisher - 全局概览</title>" in page.get_data(as_text=True)
    assert plugins.status_code == 200
    assert plugins.get_json()["ok"] is True
    assert any(item["plugin_id"] == "plugin-mp.weixin.qq.com" for item in plugins.get_json()["data"]["plugins"])
    assert wechat_plugin.status_code == 200
    assert wechat_plugin.get_json()["data"]["plugin_id"] == "plugin-mp.weixin.qq.com"


def test_settings_accounts_and_activation_routes(app) -> None:
    client = app.test_client()

    settings_response = client.post(
        "/api/settings/global",
        json={"marker_name": "Hack3rxReleaseTools", "vault_path": "vault"},
    )
    create_account_response = client.post(
        "/api/accounts",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_id": "wechat-main",
            "display_name": "Main WeChat",
            "is_default": True,
            "config": {"author": "Tester"},
        },
    )
    activate_response = client.post("/api/accounts/plugin-mp.weixin.qq.com/wechat-main/activate", json={})
    list_accounts_response = client.get("/api/accounts")

    assert settings_response.status_code == 200
    assert settings_response.get_json()["data"]["marker_name"] == "Hack3rxReleaseTools"
    assert create_account_response.status_code == 201
    created_account = create_account_response.get_json()["data"]["account"]
    assert created_account["account_id"] == "wechat-main"
    assert activate_response.status_code == 200
    assert activate_response.get_json()["data"]["active"] is True
    assert list_accounts_response.status_code == 200
    assert any(item["account_id"] == "wechat-main" for item in list_accounts_response.get_json()["data"])


def test_qrcode_login_routes_keep_compatible_task_contract(app) -> None:
    from src.main.accounts.qrcode_login_service import get_qrcode_login_service

    client = app.test_client()
    get_qrcode_login_service()._tasks.clear()

    with patch("src.main.accounts.qrcode_worker.QrcodeLoginWorker.start_task", return_value=True) as start_task:
        start_response = client.post(
            "/api/accounts/qrcode-login/start",
            json={"plugin_id": "plugin-mp.weixin.qq.com", "display_name": "QR Test"},
        )

    assert start_response.status_code == 202
    data = start_response.get_json()["data"]
    assert data["task_id"].startswith("qrl_")
    assert data["plugin_id"] == "plugin-mp.weixin.qq.com"
    assert data["status"] == "browser_opening"
    assert data["qr_image_url"] is None
    start_task.assert_called_once()

    status_response = client.get(f"/api/accounts/qrcode-login/status/{data['task_id']}")
    assert status_response.status_code == 200
    status_data = status_response.get_json()["data"]
    assert status_data["task_id"] == data["task_id"]
    assert status_data["status"] == "browser_opening"


def test_article_routes_scan_and_metadata_flow(app, tmp_path: Path) -> None:
    client = app.test_client()
    vault_root = tmp_path / "vault"
    vault_root.mkdir(parents=True, exist_ok=True)
    article_path = vault_root / "demo.md"
    article_path.write_text("# Demo Article\n\nHello world.\n", encoding="utf-8")

    client.post("/api/settings/global", json={"vault_path": str(vault_root)})
    scan_response = client.post("/api/articles/scan", json={"vault_path": str(vault_root)})
    write_metadata_response = client.post(
        "/api/articles/metadata/write",
        json={"file_path": str(article_path), "vault_root": str(vault_root)},
    )
    list_articles_response = client.get("/api/articles")

    assert scan_response.status_code == 200
    assert scan_response.get_json()["data"]["scanned_count"] == 1
    assert write_metadata_response.status_code == 200
    article_id = write_metadata_response.get_json()["data"]["article"]["article_id"]
    assert article_id

    detail_response = client.get(f"/api/articles/{article_id}")
    assert detail_response.status_code == 200
    assert detail_response.get_json()["data"]["article"]["article_id"] == article_id
    assert len(list_articles_response.get_json()["data"]) == 1


def test_message_routes_and_publish_routes_with_stubbed_publish_service(app) -> None:
    client = app.test_client()

    class PublishStub:
        def list_tasks(self):
            return {"ok": True, "tasks": [{"task_id": "publish-1", "status": "pending", "plugin_id": "plugin-demo", "account_id": "acct-1", "article_id": "art-1"}]}

        def create_publish_task(self, payload):
            return {"ok": True, "task": {"task_id": "publish-1", "status": "pending"}, "record": {"record_id": "rec-1"}}

        def get_task(self, task_id, refresh=False):
            return {"ok": True, "task": {"task_id": task_id, "status": "success"}, "latest_record": {"record_id": "rec-1"}}

        def continue_challenge(self, task_id, payload=None):
            return {"ok": True, "task": {"task_id": task_id, "status": "success"}}

        def list_records(self, task_id=None):
            return {"ok": True, "records": [{"record_id": "rec-1", "task_id": task_id or "publish-1"}]}

        def list_plugin_messages(self, **kwargs):
            return {"ok": True, "messages": [{"message_id": "msg-1", "plugin_id": "plugin-demo", "status": "pending", "title": "Need action", "level": "error", "category": "challenge"}]}

        def poll_plugin_messages(self, payload=None):
            return {"ok": True, "messages": [{"message_id": "msg-1"}]}

        def ack_plugin_messages(self, payload=None):
            return {"ok": True, "acknowledged_message_ids": list((payload or {}).get("message_ids") or [])}

        def invoke_action_callback(self, payload=None):
            return {"ok": True, "response": {"action_type": "open_page"}}

    app.extensions["platform_services"].publish = PublishStub()

    list_tasks_response = client.get("/api/publish/tasks")
    create_task_response = client.post("/api/publish/tasks", json={"plugin_id": "plugin-demo"})
    get_task_response = client.get("/api/publish/tasks/publish-1")
    list_messages_response = client.get("/api/messages")
    poll_messages_response = client.post("/api/messages/poll", json={"plugin_id": "plugin-demo"})
    ack_messages_response = client.post("/api/messages/ack", json={"message_ids": ["msg-1"], "status": "resolved"})

    assert list_tasks_response.status_code == 200
    # New contract format returns tasks grouped by status
    tasks_data = list_tasks_response.get_json()["data"]["tasks"]
    # Check pending tasks (stub returns status=pending)
    pending_tasks = tasks_data.get("pending", [])
    assert len(pending_tasks) > 0
    assert pending_tasks[0]["taskId"] == "publish-1"
    assert create_task_response.status_code == 201
    assert create_task_response.get_json()["data"]["task"]["task_id"] == "publish-1"
    assert get_task_response.status_code == 200
    assert get_task_response.get_json()["data"]["task"]["status"] == "success"
    assert list_messages_response.status_code == 200
    # New contract format returns messages with 'id' field
    messages = list_messages_response.get_json()["data"]["messages"]
    assert len(messages) > 0
    assert messages[0]["id"] == "msg-1"
    assert poll_messages_response.status_code == 200
    assert ack_messages_response.status_code == 200


def test_publish_execute_draft_uses_persistent_task_chain(app, tmp_path: Path) -> None:
    client = app.test_client()
    article_path = tmp_path / "demo.md"
    article_path.write_text("# Demo Title\n\nHello from Obsidian.", encoding="utf-8")
    cover_path = tmp_path / "cover.png"
    cover_path.write_bytes(b"cover")

    class DraftPlugin:
        def __init__(self) -> None:
            self.published_payloads: list[dict] = []

        def get_capabilities(self) -> dict:
            return {"publish_modes": ["draft"]}

        def validate_publish_payload(self, payload: dict) -> dict:
            assert payload["thumb_image"] == str(cover_path)
            return {"ok": True, "result": {"has_content": True, "has_thumb_image": True}}

        def activate_account(self, payload: dict) -> dict:
            assert payload["appid"] == "appid-123"
            assert payload["appsecret"] == "secret-123"
            return {"ok": True, "result": {"account_id": payload.get("account_id")}}

        def get_session_state(self) -> dict:
            return {"logged_in": True}

        def transform_content(self, payload: dict) -> dict:
            assert payload["article_path"] == str(article_path.resolve())
            return {"ok": True, "result": {"html": "<h1>Demo Title</h1>", "markdown": "# Demo Title"}}

        def publish_draft(self, payload: dict) -> dict:
            self.published_payloads.append(dict(payload))
            assert payload["article_html"] == "<h1>Demo Title</h1>"
            return {
                "ok": True,
                "code": "WECHAT_DRAFT_CREATED",
                "message": "draft created",
                "result": {
                    "draft_id": "draft-media-id",
                    "draft_media_id": "draft-media-id",
                    "thumb_media_id": "thumb-media-id",
                    "title": payload.get("title"),
                    "status": "success",
                },
                "task": {"status": "success"},
                "challenge": None,
                "errors": [],
                "meta": {"publish_mode": "draft"},
            }

    plugin = DraftPlugin()
    services = app.extensions["platform_services"]
    services.publish = PublishService(
        {"plugin-mp.weixin.qq.com": plugin},
        repository=PublishRepository(),
        message_store=PluginMessageStore(),
    )

    create_account_response = client.post(
        "/api/accounts",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_id": "wechat-main",
            "display_name": "Main WeChat",
            "is_default": True,
            "config": {"author_name": "Tester"},
            "credentials": {"api_key": "appid-123", "api_secret": "secret-123"},
        },
    )
    assert create_account_response.status_code == 201

    response = client.post(
        "/api/publish/execute",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_ids": ["wechat-main"],
            "file_paths": [str(article_path)],
            "publish_type": "draft",
            "config": {
                "cover": str(cover_path),
                "title": "Demo Title",
                "digest": "Demo digest",
            },
        },
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["success_count"] == 1
    assert data["failed_count"] == 0
    result = data["results"][0]
    assert result["success"] is True
    assert result["task_id"]
    assert result["record_id"]
    assert result["draft_id"] == "draft-media-id"

    task_snapshot = services.publish.get_task(result["task_id"])
    assert task_snapshot["task"]["status"] == "success"
    assert task_snapshot["latest_record"]["draft_id"] == "draft-media-id"
    assert plugin.published_payloads[0]["account_id"] == "wechat-main"


def test_publish_execute_scans_article_before_persistent_publish_record(app) -> None:
    client = app.test_client()
    services = app.extensions["platform_services"]
    vault_root = Path(services.repo_context.repo_root)
    article_path = vault_root / "db-publish-demo.md"
    article_path.write_text("# DB Publish Demo\n\nBody from vault.", encoding="utf-8")

    class DraftPlugin:
        def validate_publish_payload(self, payload: dict) -> dict:
            return {"ok": True, "result": {"has_content": True}}

        def activate_account(self, payload: dict) -> dict:
            return {"ok": True, "result": {"account_id": payload.get("account_id")}}

        def get_session_state(self) -> dict:
            return {"logged_in": True}

        def transform_content(self, payload: dict) -> dict:
            return {"ok": True, "result": {"html": "<h1>DB Publish Demo</h1>", "markdown": "# DB Publish Demo"}}

        def publish_draft(self, payload: dict) -> dict:
            return {
                "ok": True,
                "code": "WECHAT_DRAFT_CREATED",
                "message": "draft created",
                "result": {
                    "draft_id": "draft-db-id",
                    "draft_media_id": "draft-db-id",
                    "backend_app_id": "backend-app-1",
                    "backend_file_id": "backend-file-1",
                    "backend_edit_url": "https://mp.weixin.qq.com/cgi-bin/appmsg?appmsgid=backend-app-1&fileid=backend-file-1",
                    "title": payload.get("title"),
                    "status": "success",
                    "publish_method": "browser",
                },
                "task": {"status": "success"},
            }

    services.publish = PublishService(
        {"plugin-mp.weixin.qq.com": DraftPlugin()},
        repository=PublishDBRepository(runtime_db_path=services.runtime_db.path),
        message_store=PluginMessageDBStore(runtime_db_path=services.runtime_db.path),
    )
    client.post(
        "/api/accounts",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_id": "wechat-db",
            "display_name": "DB WeChat",
            "is_default": True,
            "credentials": {"api_key": "appid-db", "api_secret": "secret-db"},
        },
    )

    response = client.post(
        "/api/publish/execute",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_ids": ["wechat-db"],
            "file_paths": [str(article_path)],
            "publish_type": "draft",
            "config": {},
        },
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["success_count"] == 1
    assert data["waiting_challenge_count"] == 0
    result = data["results"][0]
    assert result["success"] is True

    article_row = services.runtime_db.fetch_one(
        "SELECT article_id, current_path, title FROM articles WHERE current_path = ?",
        ("db-publish-demo.md",),
    )
    assert article_row is not None
    assert result["article_id"] == article_row["article_id"]

    task_row = services.runtime_db.fetch_one(
        "SELECT article_id, status FROM publish_tasks WHERE task_id = ?",
        (result["task_id"],),
    )
    record_row = services.runtime_db.fetch_one(
        "SELECT article_id, draft_id, status FROM publish_records WHERE record_id = ?",
        (result["record_id"],),
    )
    addresses = services.runtime_db.fetch_all(
        "SELECT address_type, address_value FROM publish_record_addresses WHERE record_id = ?",
        (result["record_id"],),
    )
    assert task_row["article_id"] == article_row["article_id"]
    assert task_row["status"] == "success"
    assert record_row["article_id"] == article_row["article_id"]
    assert record_row["draft_id"] == "draft-db-id"
    assert any(item["address_type"] == "backend_edit_url" for item in addresses)


def test_publish_execute_waiting_challenge_is_not_counted_as_success(app, tmp_path: Path) -> None:
    client = app.test_client()
    article_path = tmp_path / "login-needed.md"
    article_path.write_text("# Login Needed\n\nBody.", encoding="utf-8")

    class WaitingPlugin:
        def validate_publish_payload(self, payload: dict) -> dict:
            return {"ok": True, "result": {"has_content": True}}

        def activate_account(self, payload: dict) -> dict:
            return {"ok": True, "result": {"account_id": payload.get("account_id")}}

        def get_session_state(self) -> dict:
            return {"logged_in": True}

        def transform_content(self, payload: dict) -> dict:
            return {"ok": True, "result": {"html": "<h1>Login Needed</h1>"}}

        def publish_draft(self, payload: dict) -> dict:
            return {
                "ok": True,
                "code": "WECHAT_BROWSER_LOGIN_REQUIRED",
                "message": "需要扫码登录",
                "result": {"status": "waiting_challenge"},
                "task": {"status": "waiting_challenge", "task_id": "plugin-task-login"},
                "challenge": {
                    "type": "browser_login",
                    "status": "pending",
                    "actions": [{"callback_name": "open_login_page"}],
                },
            }

    services = app.extensions["platform_services"]
    services.publish = PublishService(
        {"plugin-mp.weixin.qq.com": WaitingPlugin()},
        repository=PublishRepository(),
        message_store=PluginMessageStore(),
    )
    client.post(
        "/api/accounts",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_id": "wechat-login",
            "display_name": "Login WeChat",
            "is_default": True,
            "credentials": {"api_key": "appid-login", "api_secret": "secret-login"},
        },
    )

    response = client.post(
        "/api/publish/execute",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_ids": ["wechat-login"],
            "file_paths": [str(article_path)],
            "publish_type": "draft",
            "config": {"title": "Login Needed"},
        },
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["success_count"] == 0
    assert data["waiting_challenge_count"] == 1
    assert data["failed_count"] == 0
    result = data["results"][0]
    assert result["success"] is False
    assert result["waiting_challenge"] is True
    assert result["status"] == "waiting_challenge"


def test_publish_task_route_accepts_platform_id_alias_and_account_runtime(app, tmp_path: Path) -> None:
    client = app.test_client()
    article_path = tmp_path / "alias.md"
    article_path.write_text("# Alias\n\nBody.", encoding="utf-8")
    cover_path = tmp_path / "cover.png"
    cover_path.write_bytes(b"cover")

    class DraftPlugin:
        def validate_publish_payload(self, payload: dict) -> dict:
            assert payload["thumb_image"] == str(cover_path)
            return {"ok": True, "result": {"has_content": True}}

        def activate_account(self, payload: dict) -> dict:
            assert payload["appid"] == "appid-456"
            return {"ok": True, "result": {"account_id": payload.get("account_id")}}

        def get_session_state(self) -> dict:
            return {"logged_in": True}

        def transform_content(self, payload: dict) -> dict:
            return {"ok": True, "result": {"html": "<h1>Alias</h1>"}}

        def create_draft(self, payload: dict) -> dict:
            return {"ok": True, "result": {"draft_media_id": "draft-alias-id", "status": "success"}}

    services = app.extensions["platform_services"]
    services.publish = PublishService(
        {"plugin-mp.weixin.qq.com": DraftPlugin()},
        repository=PublishRepository(),
        message_store=PluginMessageStore(),
    )

    client.post(
        "/api/accounts",
        json={
            "plugin_id": "plugin-mp.weixin.qq.com",
            "account_id": "wechat-alias",
            "display_name": "Alias WeChat",
            "is_default": True,
            "credentials": {"api_key": "appid-456", "api_secret": "secret-456"},
        },
    )

    response = client.post(
        "/api/publish/tasks",
        json={
            "platform_id": "plugin-mp.weixin.qq.com",
            "account_id": "wechat-alias",
            "article_path": str(article_path),
            "publish_mode": "draft",
            "config": {"cover": str(cover_path), "title": "Alias"},
        },
    )

    assert response.status_code == 201
    result = response.get_json()["data"]
    assert result["ok"] is True
    assert result["task"]["plugin_id"] == "plugin-mp.weixin.qq.com"
    assert result["task"]["status"] == "success"
    assert result["record"]["draft_id"] == "draft-alias-id"


def test_quota_routes_reserved_and_return_501(app) -> None:
    """Test that quota routes are registered and return 501 Not Implemented."""
    client = app.test_client()

    # Test all reserved quota endpoints
    endpoints = [
        ("GET", "/api/quotas"),
        ("GET", "/api/quotas/test-quota-id"),
        ("POST", "/api/quotas"),
        ("PUT", "/api/quotas/test-quota-id"),
        ("DELETE", "/api/quotas/test-quota-id"),
        ("GET", "/api/quotas/usage"),
    ]

    for method, endpoint in endpoints:
        if method == "GET":
            response = client.get(endpoint)
        elif method == "POST":
            response = client.post(endpoint, json={})
        elif method == "PUT":
            response = client.put(endpoint, json={})
        elif method == "DELETE":
            response = client.delete(endpoint)

        assert response.status_code == 501, f"{method} {endpoint} should return 501"

        data = response.get_json()
        assert data["ok"] is False
        assert data["error"]["code"] == "not_implemented"
        assert "not yet implemented" in data["error"]["message"]


def test_health_check_route(app) -> None:
    """Test the health check endpoint."""
    client = app.test_client()

    response = client.get("/health")
    assert response.status_code == 200

    data = response.get_json()
    assert data["service"] == "ObsidianReleaseTools"
    assert data["status"] == "ok"


def test_all_console_page_routes_return_200(app) -> None:
    """Test that all console page routes are registered and return 200."""
    client = app.test_client()

    page_routes = [
        "/",
        "/overview",
        "/plugins",
        "/accounts",
        "/articles",
        "/publish",
        "/messages",
        "/analytics",
        "/settings",
    ]

    for route in page_routes:
        response = client.get(route)
        assert response.status_code == 200, f"Route {route} should return 200"
        text_data = response.get_data(as_text=True)
        assert "<title>Obsidian Publisher -" in text_data


def test_api_response_format_consistency(app) -> None:
    """Test that all API responses follow the unified format."""
    client = app.test_client()

    # Test error response format
    error_response = client.get("/api/quotas")
    error_data = error_response.get_json()
    assert "ok" in error_data
    assert error_data["ok"] is False
    assert "error" in error_data
    assert "message" in error_data["error"]
    assert "code" in error_data["error"]

    # Test success response format with plugins
    success_response = client.get("/api/plugins")
    success_data = success_response.get_json()
    assert "ok" in success_data
    assert success_data["ok"] is True
    assert "data" in success_data


def test_real_page_data_routes_replace_mock_frontend_entrypoints(app) -> None:
    """Primary page bundles should load from non-mock API paths."""
    client = app.test_client()

    endpoints = [
        "/api/overview/page-data",
        "/api/analytics/page-data",
        "/api/resource-repository/page-data",
        "/api/settings/page-data",
        "/api/quotas/page-data",
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200, endpoint
        payload = response.get_json()
        assert payload["ok"] is True, endpoint
        assert "data" in payload, endpoint


def test_local_plugin_marketplace_routes_use_real_services(app) -> None:
    client = app.test_client()

    marketplace = client.get("/api/plugins/marketplace")
    check_updates = client.post("/api/plugins/check-updates", json={})
    update_plugin = client.post("/api/plugins/plugin-mp.weixin.qq.com/update", json={})
    save_config = client.post(
        "/api/plugins/plugin-mp.weixin.qq.com/config",
        json={"config": {"enabled": True}},
    )
    whitelist_add = client.post(
        "/api/plugins/whitelist",
        json={
            "md5Hash": "0123456789abcdef0123456789abcdef",
            "pluginId": "plugin-demo",
            "pluginName": "Demo",
        },
    )
    whitelist_list = client.get("/api/plugins/whitelist")
    whitelist_delete = client.delete("/api/plugins/whitelist/0123456789abcdef0123456789abcdef")

    assert marketplace.status_code == 200
    assert marketplace.get_json()["data"]["source"] == "local"
    assert any(card["plugin_id"] == "plugin-mp.weixin.qq.com" for card in marketplace.get_json()["data"]["cards"])
    assert check_updates.status_code == 200
    assert "checks" in check_updates.get_json()["data"]
    assert update_plugin.status_code == 200
    assert update_plugin.get_json()["data"]["status"] == "up_to_date"
    assert save_config.status_code == 200
    assert save_config.get_json()["data"]["plugin_id"] == "plugin-mp.weixin.qq.com"
    assert whitelist_add.status_code == 201
    assert whitelist_list.status_code == 200
    assert any(item["md5Hash"] == "0123456789abcdef0123456789abcdef" for item in whitelist_list.get_json()["data"]["items"])
    assert whitelist_delete.status_code == 200
