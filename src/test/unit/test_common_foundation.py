from __future__ import annotations

from datetime import datetime
import logging
from pathlib import Path

from src.main.common.enums import MessageLevel
from src.main.common.errors import UnexpectedError, ValidationError, coerce_error, error_details
from src.main.common.logging import bind_log_context, get_logger, log_event, normalize_log_level
from src.main.common.models import MessageAction, MessageDisplay, PluginMessageRecord, serialize_value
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


def test_serialize_value_supports_path_set_and_nested_values() -> None:
    payload = serialize_value(
        {
            "path": Path("notes/demo.md"),
            "levels": {MessageLevel.INFO, MessageLevel.ERROR},
            "nested": {"display": MessageDisplay(channel="toast")},
        }
    )

    assert payload["path"] == "notes\\demo.md"
    assert sorted(payload["levels"]) == ["error", "info"]
    assert payload["nested"]["display"]["channel"] == "toast"


def test_coerce_error_wraps_unexpected_exception() -> None:
    error = coerce_error(ValueError("boom"), details=error_details(plugin_id="plugin-demo.example"))

    assert isinstance(error, UnexpectedError)
    assert error.code == "unexpected_error"
    assert error.details["cause_type"] == "ValueError"
    assert error.details["plugin_id"] == "plugin-demo.example"


def test_from_error_accepts_plain_exception() -> None:
    payload = from_error(RuntimeError("crash"))

    assert payload["ok"] is False
    assert payload["error"]["code"] == "unexpected_error"
    assert payload["error"]["details"]["cause_type"] == "RuntimeError"


def test_logging_helpers_bind_context_and_emit_structured_event(caplog) -> None:
    logger = logging.getLogger("common-foundation-test")
    logger.handlers.clear()
    logger.propagate = True
    logger.setLevel(logging.INFO)
    adapter = bind_log_context(logger, plugin_id="plugin-demo.example", account_id="wechat-main")

    with caplog.at_level(logging.ERROR, logger="common-foundation-test"):
        event = log_event(
            adapter,
            "publish.failed",
            "Publish failed.",
            level=MessageLevel.ERROR,
            error=ValidationError("Payload is invalid.", details={"field": "title"}),
            task_id="task-1",
        )

    assert event.context["plugin_id"] == "plugin-demo.example"
    assert event.context["task_id"] == "task-1"
    assert event.error is not None
    assert event.error["code"] == "validation_error"
    assert caplog.records[-1].event_data["context"]["account_id"] == "wechat-main"
    assert caplog.records[-1].event_data["error"]["details"]["field"] == "title"


def test_get_logger_and_normalize_log_level_expose_shared_entrypoints() -> None:
    adapter = get_logger("common-bound", article_id="art-1")

    assert isinstance(adapter, logging.LoggerAdapter)
    assert adapter.extra["context"]["article_id"] == "art-1"
    assert normalize_log_level(MessageLevel.CRITICAL) == logging.CRITICAL
