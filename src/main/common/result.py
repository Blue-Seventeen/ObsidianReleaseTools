"""Shared helpers for stable dict-based service responses."""

from __future__ import annotations

from typing import Any

from src.main.common.errors import PlatformError, coerce_error
from src.main.common.models import serialize_value


def _serialize(value: Any) -> Any:
    return serialize_value(value)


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


def from_error(error: PlatformError | Exception, *, result: Any = None, **extra: Any) -> dict[str, Any]:
    """Convert a platform error into the shared failure response shape."""

    platform_error = coerce_error(error)
    return fail_result(
        platform_error.message,
        code=platform_error.code,
        details=platform_error.details,
        result=result,
        **extra,
    )
