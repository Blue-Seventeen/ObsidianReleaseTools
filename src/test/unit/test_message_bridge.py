from src.main.plugin_manager.message_bridge import PluginMessageBridge


class MockMessagePlugin:
    def __init__(self) -> None:
        self.poll_calls: list[dict] = []
        self.ack_calls: list[dict] = []
        self.callback_calls: list[dict] = []

    def poll_messages(self, payload: dict) -> dict:
        self.poll_calls.append(dict(payload))
        cursor = payload.get("cursor")
        if cursor is None:
            return {
                "ok": True,
                "messages": [
                    {
                        "message_id": "msg-1",
                        "plugin_id": "plugin-demo",
                        "account_id": "acct-1",
                        "task_id": "publish-1",
                        "level": "error",
                        "category": "challenge",
                        "code": "QRCODE_CONFIRM_REQUIRED",
                        "title": "Need scan",
                        "message": "Scan code to continue",
                        "status": "pending",
                        "action": {
                            "callback_name": "open_publish_confirm_page",
                            "callback_payload": {"task_id": "publish-1"},
                        },
                    }
                ],
                "next_cursor": "cursor-1",
                "has_more": False,
                "queue_state": {"pending_count": 1, "working": True},
            }

        return {
            "ok": True,
            "messages": [],
            "next_cursor": cursor,
            "has_more": False,
            "queue_state": {"pending_count": 0, "working": False},
        }

    def ack_messages(self, payload: dict) -> dict:
        self.ack_calls.append(dict(payload))
        return {
            "ok": True,
            "acknowledged_message_ids": list(payload.get("message_ids") or []),
            "status": payload.get("status") or "acknowledged",
        }

    def invoke_action_callback(self, payload: dict) -> dict:
        self.callback_calls.append(dict(payload))
        return {
            "ok": True,
            "action_type": "open_page",
            "target": {"page_id": "publish_confirm"},
        }


def test_message_bridge_polls_tracks_cursor_and_acks_messages() -> None:
    plugin = MockMessagePlugin()
    bridge = PluginMessageBridge({"plugin-demo": plugin})

    first_poll = bridge.poll_plugin_messages({"plugin_id": "plugin-demo", "account_id": "acct-1"})
    second_poll = bridge.poll_plugin_messages({"plugin_id": "plugin-demo", "account_id": "acct-1"})
    ack = bridge.ack_plugin_messages({"message_ids": ["msg-1"], "status": "resolved"})

    assert first_poll["messages"][0]["message_id"] == "msg-1"
    assert first_poll["next_cursor"] == "cursor-1"
    assert plugin.poll_calls[0]["cursor"] is None
    assert plugin.poll_calls[1]["cursor"] == "cursor-1"
    assert second_poll["messages"] == []
    assert ack["messages"][0]["status"] == "resolved"
    assert plugin.ack_calls[0] == {"message_ids": ["msg-1"], "status": "resolved"}


def test_message_bridge_invokes_callback_from_stored_message() -> None:
    plugin = MockMessagePlugin()
    bridge = PluginMessageBridge({"plugin-demo": plugin})
    bridge.poll_plugin_messages({"plugin_id": "plugin-demo"})

    result = bridge.invoke_action_callback({"message_id": "msg-1"})

    assert result["ok"] is True
    assert result["callback_name"] == "open_publish_confirm_page"
    assert plugin.callback_calls[0] == {
        "callback_name": "open_publish_confirm_page",
        "callback_payload": {"task_id": "publish-1"},
    }
