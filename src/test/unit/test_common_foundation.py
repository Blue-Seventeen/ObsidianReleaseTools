from __future__ import annotations

from datetime import datetime

from src.main.common.errors import ValidationError
from src.main.common.models import MessageAction, MessageDisplay, PluginMessageRecord
from src.main.common.result import fail_result, from_error, ok_result, paged_result


def test_ok_result_serializes_models() -> None:
    record = PluginMessageRecord(
        message_id="msg-1",
        plugin_id="plugin-mp.weixin.qq.com",
        account_id="wechat-main",
        task_id="task-1",
        level="error",
        category="challenge",
        code="WECHAT_CONFIRM",
        title="Need confirm",
        message="Scan the QR code.",
        display=MessageDisplay(channel="modal", sticky=True, priority="high"),
        action=MessageAction(label="Open", callback_name="open_publish_confirm_page"),
    )

    payload = ok_result(result=record)

    assert payload["ok"] is True
    assert payload["result"]["message_id"] == "msg-1"
    assert payload["result"]["display"]["channel"] == "modal"
    assert payload["result"]["action"]["callback_name"] == "open_publish_confirm_page"


def test_fail_result_and_from_error_share_stable_shape() -> None:
    error = ValidationError("Payload is invalid.", details={"field": "title"})

    payload = from_error(error)

    assert payload == fail_result(
        "Payload is invalid.",
        code="validation_error",
        details={"field": "title"},
        result=None,
    )


def test_paged_result_wraps_items_and_cursor() -> None:
    payload = paged_result(items=["a", "b"], total=2, next_cursor="cursor-2")

    assert payload["ok"] is True
    assert payload["result"]["items"] == ["a", "b"]
    assert payload["result"]["total"] == 2
    assert payload["result"]["next_cursor"] == "cursor-2"


def test_model_to_dict_serializes_datetime() -> None:
    record = PluginMessageRecord(
        message_id="msg-2",
        plugin_id="plugin-mp.weixin.qq.com",
        account_id=None,
        task_id=None,
        level="info",
        category="log",
        code="LOG_ONLY",
        title="Info",
        message="hello",
        created_at=datetime(2026, 3, 26, 12, 0, 0),
    )

    payload = record.to_dict()

    assert payload["created_at"] == "2026-03-26T12:00:00"
