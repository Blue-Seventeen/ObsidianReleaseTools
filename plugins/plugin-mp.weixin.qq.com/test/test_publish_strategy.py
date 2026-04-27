import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.config import WechatPluginSettings
from publish.browser_draft import BrowserLoginRequired
from publish.runtime import WechatPluginMessageQueue, WechatPluginTaskStore
from publish.service import WechatPublishService


class SuccessfulDraftPublisher:
    def __init__(self, settings):
        self.settings = settings

    def publish_to_draft(self, **kwargs):
        return {
            "draft_id": "openapi-draft",
            "draft_media_id": "openapi-draft",
            "title": kwargs["title"],
            "publish_method": "openapi",
        }


class QuotaFailingDraftPublisher:
    def __init__(self, settings):
        self.settings = settings

    def publish_to_draft(self, **kwargs):
        raise RuntimeError("45009 quota exhausted")


class SuccessfulBrowserPublisher:
    def __init__(self, settings):
        self.settings = settings

    def create_draft(self, payload):
        return {
            "draft_id": "browser-draft",
            "draft_media_id": "browser-draft",
            "title": payload["title"],
            "backend_app_id": "appmsg-1",
            "backend_file_id": "file-1",
            "backend_edit_url": "https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&appmsgid=appmsg-1",
            "publish_method": "browser",
        }


class LoginRequiredBrowserPublisher:
    def __init__(self, settings):
        self.settings = settings

    def create_draft(self, payload):
        raise BrowserLoginRequired("login required")


def build_service(draft_cls, browser_cls=SuccessfulBrowserPublisher):
    return WechatPublishService(
        settings=WechatPluginSettings(appid="appid", appsecret="secret"),
        draft_publisher_cls=draft_cls,
        browser_publisher_cls=browser_cls,
        message_queue=WechatPluginMessageQueue(),
        task_store=WechatPluginTaskStore(),
    )


def test_openapi_success_does_not_fallback_to_browser() -> None:
    service = build_service(SuccessfulDraftPublisher)

    result = service.publish_draft_with_fallback(
        {"task_id": "task-1", "account_id": "acct-1", "title": "Demo", "article_markdown": "# Demo"}
    )
    messages = service.poll_messages({"task_id": "task-1"})

    assert result["ok"] is True
    assert result["result"]["draft_id"] == "openapi-draft"
    assert result["task"]["status"] == "success"
    assert result["meta"]["publish_method"] == "openapi"
    assert messages["messages"] == []


def test_openapi_quota_error_falls_back_to_browser_and_emits_message() -> None:
    service = build_service(QuotaFailingDraftPublisher)

    result = service.publish_draft_with_fallback(
        {"task_id": "task-2", "account_id": "acct-1", "title": "Demo", "article_markdown": "# Demo"}
    )
    messages = service.poll_messages({"task_id": "task-2"})

    assert result["ok"] is True
    assert result["result"]["draft_id"] == "browser-draft"
    assert result["meta"]["fallback_used"] is True
    assert result["meta"]["publish_method"] == "browser"
    assert messages["messages"][0]["code"] == "WECHAT_OPENAPI_QUOTA_INSUFFICIENT"
    assert messages["messages"][0]["level"] == "warning"


def test_browser_login_required_returns_waiting_challenge() -> None:
    service = build_service(QuotaFailingDraftPublisher, browser_cls=LoginRequiredBrowserPublisher)

    result = service.publish_draft_with_fallback(
        {"task_id": "task-3", "account_id": "acct-1", "title": "Demo", "article_markdown": "# Demo"}
    )

    assert result["ok"] is True
    assert result["task"]["status"] == "waiting_challenge"
    assert result["challenge"]["type"] == "manual_confirm"
    assert result["challenge"]["actions"][0]["callback_name"] == "open_login_page"


def test_get_task_returns_plugin_snapshot() -> None:
    service = build_service(SuccessfulDraftPublisher)

    service.publish_draft_with_fallback(
        {"task_id": "task-4", "account_id": "acct-1", "title": "Demo", "article_markdown": "# Demo"}
    )
    result = service.get_task("task-4")

    assert result["ok"] is True
    assert result["task"]["status"] == "success"
