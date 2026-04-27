from src.main.publish.service import PublishService
from src.main.publish.repository import PublishRepository
from src.main.plugin_manager.message_bridge import PluginMessageStore


class MockPublishPlugin:
    def __init__(self, *, require_challenge: bool = False) -> None:
        self.require_challenge = require_challenge
        self.calls: list[str] = []
        self.resolve_payloads: list[dict] = []

    def get_capabilities(self) -> dict:
        return {
            "publish_modes": ["draft", "one_click"],
            "message_queue": {"poll": True, "ack": True, "action_callback": True},
        }

    def validate_publish_payload(self, payload: dict) -> dict:
        self.calls.append("validate_publish_payload")
        assert payload["title"] == "Demo"
        return {"valid": True, "normalized_title": payload["title"]}

    def activate_account(self, payload: dict) -> dict:
        self.calls.append("activate_account")
        return {"active": True, "account_id": payload.get("account_id")}

    def get_session_state(self) -> dict:
        self.calls.append("get_session_state")
        return {"logged_in": True}

    def login(self, payload: dict) -> dict:
        self.calls.append("login")
        return {"ok": True, "state": {"logged_in": True}, "result": {"logged_in": True}}

    def transform_content(self, payload: dict) -> dict:
        self.calls.append("transform_content")
        return {
            "html": f"<p>{payload['article_markdown']}</p>",
            "ast": {"type": "doc", "text": payload["article_markdown"]},
        }

    def publish_one_click(self, payload: dict) -> dict:
        self.calls.append("publish_one_click")
        if self.require_challenge:
            return {
                "ok": True,
                "code": "QRCODE_CONFIRM_REQUIRED",
                "message": "Need scan",
                "task": {"task_id": "plugin-task-1", "status": "waiting_challenge"},
                "challenge": {
                    "challenge_id": "challenge-1",
                    "type": "qrcode",
                    "message": "Scan code to continue",
                    "payload": {"ticket": "ticket-123"},
                },
                "result": {"draft_id": "draft-1"},
            }

        return {
            "ok": True,
            "result": {
                "draft_id": "draft-1",
                "platform_article_id": "platform-article-1",
                "status": "success",
            },
        }

    def resolve_challenge(self, payload: dict) -> dict:
        self.calls.append("resolve_challenge")
        self.resolve_payloads.append(dict(payload))
        return {
            "ok": True,
            "result": {
                "draft_id": "draft-1",
                "platform_article_id": "platform-article-1",
                "status": "success",
            },
        }

    def get_task(self, task_id: str) -> dict:
        self.calls.append("get_task")
        return {
            "ok": True,
            "task": {"task_id": task_id, "status": "success"},
            "result": {"platform_article_id": "platform-article-1"},
        }

    def poll_messages(self, payload: dict) -> dict:
        self.calls.append("poll_messages")
        return {"ok": True, "messages": [], "next_cursor": payload.get("cursor"), "has_more": False, "queue_state": {}}

    def ack_messages(self, payload: dict) -> dict:
        self.calls.append("ack_messages")
        return {"ok": True, "acknowledged_message_ids": list(payload.get("message_ids") or [])}

    def invoke_action_callback(self, payload: dict) -> dict:
        self.calls.append("invoke_action_callback")
        return {"ok": True, "action_type": "open_page"}


class MockFallbackMessagePlugin(MockPublishPlugin):
    def create_draft(self, payload: dict) -> dict:
        self.calls.append("create_draft")
        return {
            "ok": True,
            "result": {"draft_id": "draft-fallback", "status": "success"},
            "task": {"task_id": payload["task_id"], "status": "success"},
            "meta": {"fallback_used": True},
        }

    def poll_messages(self, payload: dict) -> dict:
        self.calls.append("poll_messages")
        return {
            "ok": True,
            "messages": [
                {
                    "message_id": "msg-fallback",
                    "plugin_id": "plugin-demo",
                    "account_id": payload.get("account_id") or "",
                    "task_id": payload.get("task_id") or "",
                    "level": "warning",
                    "category": "publish",
                    "code": "WECHAT_OPENAPI_QUOTA_INSUFFICIENT",
                    "title": "OpenAPI fallback",
                    "message": "OpenAPI failed; browser fallback was used.",
                    "status": "pending",
                }
            ],
            "next_cursor": "cursor-fallback",
            "has_more": False,
            "queue_state": {"pending_count": 1, "working": False},
        }


class MockBrowserAwarePlugin(MockFallbackMessagePlugin):
    def __init__(self) -> None:
        super().__init__()
        self.received_publish_provider = None
        self.received_callback_provider = None
        self.received_callback_context = None

    def create_draft(self, payload: dict) -> dict:
        self.received_publish_provider = payload.get("browser_provider")
        return super().create_draft(payload)

    def poll_messages(self, payload: dict) -> dict:
        response = super().poll_messages(payload)
        response["messages"][0]["action"] = {
            "callback_name": "open_login_page",
            "callback_payload": {
                "account_id": payload.get("account_id") or "",
                "task_id": payload.get("task_id") or "",
            },
        }
        return response

    def invoke_action_callback(self, payload: dict) -> dict:
        self.calls.append("invoke_action_callback")
        callback_payload = dict(payload.get("callback_payload") or {})
        self.received_callback_provider = callback_payload.get("browser_provider")
        self.received_callback_context = callback_payload.get("browser_context")
        return {
            "ok": True,
            "result": {"opened": True, "context": self.received_callback_context},
        }


def test_publish_service_creates_successful_publish_task() -> None:
    plugin = MockPublishPlugin()
    # Use in-memory repository for test isolation
    service = PublishService(
        {"plugin-demo": plugin},
        repository=PublishRepository(),
        message_store=PluginMessageStore(),
    )

    result = service.create_publish_task(
        {
            "plugin_id": "plugin-demo",
            "account_id": "acct-1",
            "article_id": "article-1",
            "publish_mode": "one_click",
            "account_context": {"account_id": "acct-1", "display_name": "Main"},
            "payload": {"title": "Demo", "article_markdown": "# Hello"},
        }
    )

    task_snapshot = service.get_task(result["task"]["task_id"])

    assert result["ok"] is True
    assert result["task"]["status"] == "success"
    assert result["record"]["draft_id"] == "draft-1"
    assert result["record"]["platform_article_id"] == "platform-article-1"
    assert task_snapshot["task"]["transformed_content"]["html"] == "<p># Hello</p>"
    assert plugin.calls[:5] == [
        "validate_publish_payload",
        "activate_account",
        "get_session_state",
        "transform_content",
        "publish_one_click",
    ]


def test_publish_service_handles_challenge_and_continue_flow() -> None:
    plugin = MockPublishPlugin(require_challenge=True)
    # Use in-memory repository for test isolation
    service = PublishService(
        {"plugin-demo": plugin},
        repository=PublishRepository(),
        message_store=PluginMessageStore(),
    )

    created = service.create_publish_task(
        {
            "plugin_id": "plugin-demo",
            "account_id": "acct-1",
            "article_id": "article-1",
            "publish_mode": "one_click",
            "account_context": {"account_id": "acct-1"},
            "payload": {"title": "Demo", "article_markdown": "# Hello"},
        }
    )
    continued = service.continue_challenge(created["task"]["task_id"], {"confirmed": True})

    assert created["ok"] is True
    assert created["task"]["status"] == "waiting_challenge"
    assert created["challenge"]["type"] == "qrcode"
    assert continued["ok"] is True
    assert continued["task"]["status"] == "success"
    assert plugin.resolve_payloads[0]["ticket"] == "ticket-123"
    assert plugin.resolve_payloads[0]["confirmed"] is True


def test_publish_service_syncs_plugin_messages_after_publish() -> None:
    plugin = MockFallbackMessagePlugin()
    service = PublishService(
        {"plugin-demo": plugin},
        repository=PublishRepository(),
        message_store=PluginMessageStore(),
    )

    created = service.create_publish_task(
        {
            "plugin_id": "plugin-demo",
            "account_id": "acct-1",
            "article_id": "article-1",
            "publish_mode": "draft",
            "account_context": {"account_id": "acct-1"},
            "payload": {"title": "Demo", "article_markdown": "# Hello"},
        }
    )
    messages = service.list_plugin_messages(task_id=created["task"]["task_id"])

    assert created["ok"] is True
    assert messages["messages"][0]["code"] == "WECHAT_OPENAPI_QUOTA_INSUFFICIENT"
    assert "poll_messages" in plugin.calls


def test_publish_service_injects_platform_browser_provider_without_persisting_it() -> None:
    plugin = MockBrowserAwarePlugin()
    provider = object()
    service = PublishService(
        {"plugin-demo": plugin},
        repository=PublishRepository(),
        message_store=PluginMessageStore(),
        browser_provider=provider,
    )

    created = service.create_publish_task(
        {
            "plugin_id": "plugin-demo",
            "account_id": "acct-1",
            "article_id": "article-1",
            "publish_mode": "draft",
            "account_context": {"account_id": "acct-1"},
            "payload": {"title": "Demo", "article_markdown": "# Hello"},
        }
    )
    task_snapshot = service.get_task(created["task"]["task_id"])
    messages = service.list_plugin_messages(task_id=created["task"]["task_id"])
    callback_result = service.invoke_action_callback({"message_id": messages["messages"][0]["message_id"]})

    assert plugin.received_publish_provider is provider
    assert plugin.received_callback_provider is provider
    assert plugin.received_callback_context["managed_by"] == "platform"
    assert "browser_provider" not in task_snapshot["task"]["request_payload"]
    assert "browser_provider" not in callback_result["callback_payload"]
