from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.config import build_settings
from publish import assets as publish_assets
from publish.service import WechatDraftPublisher


class FakeWechatApiClient:
    def __init__(self) -> None:
        self.access_token_requests = 0
        self.uploaded_image_paths: list[str] = []
        self.uploaded_image_bytes: list[dict[str, Any]] = []
        self.uploaded_thumbs: list[str] = []
        self.last_draft_payload: dict[str, Any] | None = None
        self.last_publish_payload: dict[str, Any] | None = None

    def get_access_token(self) -> str:
        self.access_token_requests += 1
        return "access-token"

    def upload_thumb(self, access_token: str, image_path: str) -> str:
        self.uploaded_thumbs.append(str(Path(image_path).resolve()))
        return "thumb-media-id"

    def upload_article_image(self, access_token: str, image_path: str) -> str:
        resolved_path = str(Path(image_path).resolve())
        self.uploaded_image_paths.append(resolved_path)
        return f"https://wechat.example/{Path(image_path).name}"

    def upload_article_image_bytes(
        self,
        access_token: str,
        file_name: str,
        content: bytes,
        *,
        content_type: str = "image/jpeg",
    ) -> str:
        self.uploaded_image_bytes.append(
            {
                "file_name": file_name,
                "content": content,
                "content_type": content_type,
            }
        )
        return f"https://wechat.example/{file_name}"

    def add_draft(
        self,
        *,
        access_token: str,
        thumb_media_id: str,
        title: str,
        author: str,
        content: str,
        digest: str = "",
    ) -> str:
        self.last_draft_payload = {
            "access_token": access_token,
            "thumb_media_id": thumb_media_id,
            "title": title,
            "author": author,
            "content": content,
            "digest": digest,
        }
        return "draft-media-id"

    def submit_freepublish(self, *, access_token: str, media_id: str) -> dict[str, Any]:
        self.last_publish_payload = {
            "access_token": access_token,
            "media_id": media_id,
        }
        return {
            "publish_id": "publish-task-id",
            "msg_data_id": "msg-data-id",
        }


class FakeRemoteResponse:
    def __init__(self, content: bytes, content_type: str) -> None:
        self.content = content
        self.headers = {"Content-Type": content_type}

    def raise_for_status(self) -> None:
        return None


class FakeRequests:
    def __init__(self, content: bytes, content_type: str) -> None:
        self.content = content
        self.content_type = content_type
        self.calls: list[tuple[str, int]] = []

    def get(self, url: str, timeout: int = 60) -> FakeRemoteResponse:
        self.calls.append((url, timeout))
        return FakeRemoteResponse(self.content, self.content_type)


def flatten_tokens(tokens: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    flattened: list[dict[str, Any]] = []

    def visit(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                visit(item)
            return
        if not isinstance(value, dict):
            return
        if "type" in value:
            flattened.append(value)
        for nested in value.values():
            if isinstance(nested, (list, dict)):
                visit(nested)

    visit(tokens or [])
    return flattened


def test_build_article_html_uses_vendored_marktrans_pipeline() -> None:
    settings = build_settings(
        {
            "marktrans_style_id": 2,
        },
        persist_to_env=False,
        persist_tokens=False,
    )
    publisher = WechatDraftPublisher(settings=settings)

    html, ast_tokens, active_style = publisher.build_article_html(
        article_markdown="# Title\n\nParagraph",
        marktrans_style_id=2,
    )

    assert ast_tokens is not None
    assert any(token.get("type") == "heading" for token in ast_tokens)
    assert "Title" in html
    assert "Paragraph" in html
    assert active_style is not None
    assert int(active_style["id"]) == 2


def test_build_article_html_rejects_html_file_path(tmp_path) -> None:
    html_file = tmp_path / "article.html"
    html_file.write_text("<h1>Title</h1>", encoding="utf-8")

    settings = build_settings({}, persist_to_env=False, persist_tokens=False)
    publisher = WechatDraftPublisher(settings=settings)

    try:
        publisher.build_article_html(article_path=str(html_file))
    except ValueError as exc:
        assert "不再支持 HTML 文件路径" in str(exc)
    else:
        raise AssertionError("HTML file path should be rejected")


def test_build_article_html_rewrites_ast_image_and_embed_tokens(tmp_path, monkeypatch) -> None:
    local_image = tmp_path / "local.png"
    local_image.write_bytes(b"local-image")
    remote_tmp_dir = tmp_path / "wechat-tmp"

    fake_requests = FakeRequests(content=b"remote-image", content_type="image/png")
    monkeypatch.setattr(publish_assets, "_load_requests", lambda: fake_requests)
    monkeypatch.setattr(publish_assets, "TMP_DIR", remote_tmp_dir)

    fake_api_client = FakeWechatApiClient()
    settings = build_settings({"marktrans_style_id": 2}, persist_to_env=False, persist_tokens=False)
    publisher = WechatDraftPublisher(settings=settings, api_client=fake_api_client)

    html, ast_tokens, _ = publisher.build_article_html(
        article_markdown="![Remote](https://example.com/remote.png)\n\n![Local](local.png)\n\n![[local.png]]",
        attachment_directory_path=str(tmp_path),
        marktrans_style_id=2,
        upload_assets_to_wechat=True,
        wechat_access_token="access-token",
    )

    assert ast_tokens is not None
    assert fake_requests.calls == [("https://example.com/remote.png", 60)]
    assert len(fake_api_client.uploaded_image_paths) == 2
    assert Path(fake_api_client.uploaded_image_paths[0]).parent == remote_tmp_dir.resolve()
    assert Path(fake_api_client.uploaded_image_paths[0]).suffix.lower() == ".png"
    assert fake_api_client.uploaded_image_paths[1] == str(local_image.resolve())
    assert not fake_api_client.uploaded_image_bytes

    flat_tokens = flatten_tokens(ast_tokens)
    remote_token = next(token for token in flat_tokens if token.get("type") == "image" and token.get("alt") == "Remote")
    local_token = next(token for token in flat_tokens if token.get("type") == "image" and token.get("alt") == "Local")
    embed_token = next(token for token in flat_tokens if token.get("type") == "embed")

    assert remote_token["src"].startswith("https://wechat.example/wechat-asset-")
    assert local_token["src"] == "https://wechat.example/local.png"
    assert embed_token["src"] == "https://wechat.example/local.png"
    assert str(embed_token["base64_encoded"]).startswith("data:image/")
    assert "https://wechat.example/wechat-asset-" in html
    assert html.count("https://wechat.example/local.png") >= 2
    assert "data:image/" not in html


def test_publish_to_draft_uses_processed_ast_image_urls(tmp_path) -> None:
    thumb_image = tmp_path / "thumb.png"
    thumb_image.write_bytes(b"thumb-image")
    local_image = tmp_path / "local.png"
    local_image.write_bytes(b"local-image")

    fake_api_client = FakeWechatApiClient()
    settings = build_settings(
        {
            "marktrans_style_id": 2,
            "author": "tester",
        },
        persist_to_env=False,
        persist_tokens=False,
    )
    publisher = WechatDraftPublisher(settings=settings, api_client=fake_api_client)

    result = publisher.publish_to_draft(
        article_markdown="# Draft Title\n\n![Local](local.png)\n\n![[local.png]]",
        attachment_directory_path=str(tmp_path),
        thumb_image=str(thumb_image),
        marktrans_style_id=2,
    )

    assert result["draft_id"] == "draft-media-id"
    assert result["draft_media_id"] == "draft-media-id"
    assert result["thumb_media_id"] == "thumb-media-id"
    assert fake_api_client.access_token_requests == 1
    assert fake_api_client.uploaded_thumbs == [str(thumb_image.resolve())]
    assert fake_api_client.uploaded_image_paths == [str(local_image.resolve())]
    assert fake_api_client.last_draft_payload is not None
    assert fake_api_client.last_draft_payload["title"] == "Draft Title"
    assert fake_api_client.last_draft_payload["content"].count("https://wechat.example/local.png") >= 2
    assert "data:image/" not in fake_api_client.last_draft_payload["content"]

    parsed_ast = result["parsed_ast"]
    assert parsed_ast is not None
    embed_token = next(token for token in flatten_tokens(parsed_ast) if token.get("type") == "embed")
    assert str(embed_token["base64_encoded"]).startswith("data:image/")


def test_publish_one_click_submits_freepublish_after_draft(tmp_path) -> None:
    thumb_image = tmp_path / "thumb.png"
    thumb_image.write_bytes(b"thumb-image")

    fake_api_client = FakeWechatApiClient()
    settings = build_settings(
        {
            "marktrans_style_id": 2,
            "author": "tester",
        },
        persist_to_env=False,
        persist_tokens=False,
    )
    publisher = WechatDraftPublisher(settings=settings, api_client=fake_api_client)

    result = publisher.publish_one_click(
        article_markdown="# One Click Title\n\n正文",
        thumb_image=str(thumb_image),
        marktrans_style_id=2,
    )

    assert result["draft_media_id"] == "draft-media-id"
    assert result["publish_id"] == "publish-task-id"
    assert result["msg_data_id"] == "msg-data-id"
    assert fake_api_client.last_publish_payload == {
        "access_token": "access-token",
        "media_id": "draft-media-id",
    }


def test_output_rewritten_full_document_ast(tmp_path, monkeypatch) -> None:
    article_path = (
        Path(__file__).resolve().parents[1]
        / "lib"
        / "marktrans"
        / "res"
        / "test"
        / "测试文档 — 全量.md"
    )
    remote_tmp_dir = tmp_path / "wechat-tmp"

    fake_requests = FakeRequests(content=b"remote-image", content_type="image/png")
    monkeypatch.setattr(publish_assets, "_load_requests", lambda: fake_requests)
    monkeypatch.setattr(publish_assets, "TMP_DIR", remote_tmp_dir)

    fake_api_client = FakeWechatApiClient()
    settings = build_settings({"marktrans_style_id": 2}, persist_to_env=False, persist_tokens=False)
    publisher = WechatDraftPublisher(settings=settings, api_client=fake_api_client)

    _, ast_tokens, _ = publisher.build_article_html(
        article_path=str(article_path),
        attachment_directory_path=str(article_path.parent),
        marktrans_style_id=2,
        upload_assets_to_wechat=True,
        wechat_access_token="access-token",
    )

    assert ast_tokens is not None

    embed_token = next(token for token in flatten_tokens(ast_tokens) if token.get("type") == "embed")
    assert embed_token["target"] == str((article_path.parent / "本地嵌入图片.jpeg").resolve())
    assert embed_token["src"] == "https://wechat.example/本地嵌入图片.jpeg"

    print("\n=== Rewritten Full AST ===")
    print(json.dumps(ast_tokens, ensure_ascii=False, indent=2))
