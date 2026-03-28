from src.test.mock_frontend_server import build_mock_frontend_app


def test_mock_frontend_server_smoke() -> None:
    app = build_mock_frontend_app()
    client = app.test_client()

    page = client.get("/")
    overview = client.get("/api/overview")
    plugins = client.get("/api/plugins")
    accounts = client.get("/api/accounts")
    tasks = client.get("/api/publish/tasks")
    messages = client.get("/api/messages")

    assert page.status_code == 200
    assert "全局概览".encode("utf-8") in page.data
    assert overview.status_code == 200
    assert overview.get_json()["data"]["stats"]["plugins_loaded"] >= 1
    assert plugins.status_code == 200
    assert len(plugins.get_json()["data"]["plugins"]) >= 1
    assert accounts.status_code == 200
    assert len(accounts.get_json()["data"]) >= 1
    assert tasks.status_code == 200
    assert len(tasks.get_json()["data"]["tasks"]) >= 1
    assert messages.status_code == 200
    assert len(messages.get_json()["data"]["messages"]) >= 1
