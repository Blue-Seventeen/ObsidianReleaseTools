import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from publish.service import WechatDraftPublisher
from web.app import create_plugin_web_app


def test_settings_routes_persist_and_clear(tmp_path) -> None:
    env_file = tmp_path / ".env"
    app = create_plugin_web_app(env_file=env_file)
    client = app.test_client()

    initial_response = client.get("/api/settings")
    initial_data = initial_response.get_json()
    assert initial_response.status_code == 200
    assert initial_data["persisted"] is False
    assert initial_data["settings"]["appid"] == ""

    persist_response = client.post(
        "/api/settings/persist",
        json={
            "appid": "wx-demo",
            "appsecret": "secret-demo",
            "author": "codex",
            "use_stable_token": True,
        },
    )
    persist_data = persist_response.get_json()
    assert persist_response.status_code == 200
    assert persist_data["ok"] is True
    assert env_file.exists()

    loaded_response = client.get("/api/settings")
    loaded_data = loaded_response.get_json()
    assert loaded_response.status_code == 200
    assert loaded_data["persisted"] is True
    assert loaded_data["settings"]["appid"] == "wx-demo"
    assert loaded_data["settings"]["appsecret"] == "secret-demo"

    clear_response = client.post("/api/settings/clear", json={})
    clear_data = clear_response.get_json()
    assert clear_response.status_code == 200
    assert clear_data["ok"] is True
    assert not env_file.exists()


def test_index_page_renders_section_navigation(tmp_path) -> None:
    env_file = tmp_path / ".env"
    app = create_plugin_web_app(env_file=env_file)
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert b'id="mainSectionNav"' in response.data
    assert b'id="saveSessionSettingsBtn"' in response.data
    assert b'id="loadMarkdownByPathBtn"' in response.data
    assert b'id="publishOneClickBtn"' in response.data
    assert b'<select id="marktransStyleId"></select>' in response.data
    assert b'id="currentMarktransStyleSelect"' in response.data
    assert b'data-section-target="settings"' in response.data
    assert b'data-section-target="publish"' in response.data


def test_marktrans_routes_are_available(tmp_path) -> None:
    env_file = tmp_path / ".env"
    app = create_plugin_web_app(env_file=env_file)
    client = app.test_client()

    workbench_response = client.get("/workbench")
    assert workbench_response.status_code == 200
    assert b"MarkTrans" in workbench_response.data
    assert b"marktrans-nav-pending" in workbench_response.data

    docs_response = client.get("/docs")
    assert docs_response.status_code == 200
    assert b'href="/docs"' in docs_response.data

    styles_response = client.get("/api/style/list")
    styles_data = styles_response.get_json()
    assert styles_response.status_code == 200
    assert isinstance(styles_data, list)
    assert styles_data

    active_style_response = client.get("/api/style/active")
    active_style_data = active_style_response.get_json()
    assert active_style_response.status_code == 200
    assert int(active_style_data["id"]) >= 1


def test_markdown_transform_returns_marktrans_result(tmp_path) -> None:
    env_file = tmp_path / ".env"
    app = create_plugin_web_app(env_file=env_file)
    client = app.test_client()

    response = client.post(
        "/api/markdown/transform",
        json={
            "article_markdown": "# 标题\n\n正文内容",
            "marktrans_style_id": 1,
        },
    )
    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert "标题" in data["result"]["html"]
    assert isinstance(data["result"]["ast"], list)
    assert data["result"]["active_marktrans_style"]["id"] == 1


def test_markdown_load_reads_file_content(tmp_path) -> None:
    env_file = tmp_path / ".env"
    markdown_file = tmp_path / "demo.md"
    markdown_file.write_text("# 标题\n\n正文", encoding="utf-8")
    app = create_plugin_web_app(env_file=env_file)
    client = app.test_client()

    response = client.post(
        "/api/markdown/load",
        json={
            "article_path": str(markdown_file),
        },
    )
    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert data["result"]["article_markdown"] == "# 标题\n\n正文"
    assert data["result"]["attachment_directory_path"] == str(tmp_path.resolve())


def test_publish_one_click_route_uses_markdown_or_path_payload(tmp_path, monkeypatch) -> None:
    env_file = tmp_path / ".env"
    app = create_plugin_web_app(env_file=env_file)
    client = app.test_client()
    captured: dict[str, object] = {}

    def fake_publish_one_click(self, **kwargs):
        captured.update(kwargs)
        return {
            "draft_media_id": "draft-media-id",
            "publish_id": "publish-task-id",
            "msg_data_id": "msg-data-id",
        }

    monkeypatch.setattr(WechatDraftPublisher, "publish_one_click", fake_publish_one_click)

    response = client.post(
        "/api/publish/one-click",
        json={
            "article_markdown": "# 标题\n\n正文内容",
            "title": "测试标题",
            "marktrans_style_id": 3,
        },
    )
    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert data["result"]["publish_id"] == "publish-task-id"
    assert captured["article_markdown"] == "# 标题\n\n正文内容"
    assert captured["title"] == "测试标题"
    assert captured["marktrans_style_id"] == 3
    assert "article_html" not in captured
    assert "article_ast" not in captured
