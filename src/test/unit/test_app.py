from src.main.web.app import create_app


def test_health_endpoint() -> None:
    app = create_app()
    client = app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "service": "ObsidianReleaseTools",
        "status": "ok",
    }


def test_console_shell_renders_platform_workspace() -> None:
    app = create_app()
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert "Obsidian Publisher".encode("utf-8") in response.data
    assert "Frontend Refactor".encode("utf-8") in response.data
    assert b"Ctrl K" in response.data
    assert b'id="main-content"' in response.data
