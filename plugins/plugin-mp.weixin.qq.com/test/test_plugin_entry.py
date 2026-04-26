import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import plugin as plugin_module
from plugin import get_plugin


def test_get_plugin_returns_wechat_plugin() -> None:
    plugin = get_plugin()

    assert plugin.metadata.plugin_id == "plugin-mp.weixin.qq.com"
    assert plugin.metadata.platform == "mp.weixin.qq.com"


def test_publish_draft_returns_standard_envelope(monkeypatch) -> None:
    class FakeDraftPublisher:
        def __init__(self, settings):
            self.settings = settings

        def publish_to_draft(self, **kwargs):
            return {
                "draft_id": "draft-media-id",
                "draft_media_id": "draft-media-id",
                "title": kwargs["title"],
            }

    monkeypatch.setattr(plugin_module, "WechatDraftPublisher", FakeDraftPublisher)

    plugin = get_plugin()
    result = plugin.publish_draft({"title": "Demo", "article_markdown": "# Demo"})

    assert result["ok"] is True
    assert result["code"] == "WECHAT_DRAFT_CREATED"
    assert result["task"]["status"] == "success"
    assert result["result"]["draft_id"] == "draft-media-id"
