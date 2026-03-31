"""Shared logging payloads and adapters for platform-side services."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.main.common.constants import APP_NAME
from src.main.common.enums import MessageLevel
from src.main.common.errors import coerce_error
from src.main.common.models import SerializableModel, serialize_value


def _compact_mapping(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        key: serialize_value(value)
        for key, value in payload.items()
        if value is not None and value != {}
    }


@dataclass
class LogContext(SerializableModel):
    plugin_id: str | None = None
    account_id: str | None = None
    task_id: str | None = None
    article_id: str | None = None
    request_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = super().to_dict()
        extra = payload.pop("extra", {})
        payload.update(extra)
        return _compact_mapping(payload)


@dataclass
class LogEvent(SerializableModel):
    event: str
    level: str
    message: str
    context: dict[str, Any] = field(default_factory=dict)
    error: dict[str, Any] | None = None
    created_at: datetime = field(default_factory=datetime.now)


def normalize_log_level(level: MessageLevel | str | int) -> int:
    if isinstance(level, int):
        return level
    if isinstance(level, MessageLevel):
        name = level.value.upper()
    else:
        name = level.upper()
    return getattr(logging, name, logging.INFO)


def get_logger(name: str = APP_NAME, **context: Any) -> logging.Logger | logging.LoggerAdapter:
    logger = logging.getLogger(name)
    if not context:
        return logger
    return bind_log_context(logger, **context)


def bind_log_context(logger: logging.Logger | logging.LoggerAdapter, **context: Any) -> logging.LoggerAdapter:
    base_logger = logger.logger if isinstance(logger, logging.LoggerAdapter) else logger
    current_context = {}
    if isinstance(logger, logging.LoggerAdapter):
        current_context = dict(logger.extra.get("context", {}))
    current_context.update(_compact_mapping(context))
    return logging.LoggerAdapter(base_logger, {"context": current_context})


def build_log_event(
    event: str,
    *,
    level: MessageLevel | str = MessageLevel.INFO,
    message: str | None = None,
    error: Exception | None = None,
    **context: Any,
) -> LogEvent:
    resolved_level = level.value if isinstance(level, MessageLevel) else level.lower()
    error_payload = None
    if error is not None:
        error_payload = coerce_error(error).to_dict()
    return LogEvent(
        event=event,
        level=resolved_level,
        message=message or event,
        context=_compact_mapping(context),
        error=error_payload,
    )


def log_event(
    logger: logging.Logger | logging.LoggerAdapter,
    event: str,
    message: str | None = None,
    *,
    level: MessageLevel | str | int = MessageLevel.INFO,
    error: Exception | None = None,
    **context: Any,
) -> LogEvent:
    base_logger = logger.logger if isinstance(logger, logging.LoggerAdapter) else logger
    bound_context = {}
    if isinstance(logger, logging.LoggerAdapter):
        bound_context = dict(logger.extra.get("context", {}))
    bound_context.update(_compact_mapping(context))
    event_level = level
    if isinstance(level, int):
        event_level = logging.getLevelName(level).lower()
    log_payload = build_log_event(
        event,
        level=event_level,
        message=message,
        error=error,
        **bound_context,
    )
    base_logger.log(
        normalize_log_level(level),
        log_payload.message,
        extra={
            "context": dict(bound_context),
            "event_data": log_payload.to_dict(),
        },
    )
    return log_payload
