"""Shared helpers for stable dict-based service responses."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from src.main.common.errors import PlatformError


def _serialize(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    if isinstance(value, tuple):
        return [_serialize(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _serialize(item) for key, item in value.items()}
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _serialize(value.to_dict())
    return value


def ok_result(message: str = "ok", result: Any = None, **extra: Any) -> dict[str, Any]:
    """Return a successful service response."""

    payload = {
        "ok": True,
        "message": message,
        "result": _serialize(result),
    }
    payload.update({key: _serialize(value) for key, value in extra.items()})
    return payload


def fail_result(
    message: str,
    *,
    code: str = "error",
    details: dict[str, Any] | None = None,
    result: Any = None,
    **extra: Any,
) -> dict[str, Any]:
    """Return a failed service response."""

    payload = {
        "ok": False,
        "message": message,
        "error": {
            "code": code,
            "details": _serialize(details or {}),
        },
        "result": _serialize(result),
    }
    payload.update({key: _serialize(value) for key, value in extra.items()})
    return payload


def paged_result(items: list[Any], total: int, next_cursor: str | None = None, **extra: Any) -> dict[str, Any]:
    """Return a successful paged payload."""

    return ok_result(
        result={
            "items": items,
            "total": total,
            "next_cursor": next_cursor,
        },
        **extra,
    )


def from_error(error: PlatformError, *, result: Any = None, **extra: Any) -> dict[str, Any]:
    """Convert a platform error into the shared failure response shape."""

    return fail_result(
        error.message,
        code=error.code,
        details=error.details,
        result=result,
        **extra,
    )
