from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any


def _serialize(value: Any) -> Any:
    """把 dataclass 等对象转换成可序列化结果。"""
    if value is None:
        return None
    if is_dataclass(value):
        return asdict(value)
    return value


def ok_result(
    result: Any = None,
    *,
    message: str = "success",
    code: str = "OK",
    task: Any = None,
    challenge: Any = None,
    errors: list[Any] | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """构造统一成功返回结构。"""
    return {
        "ok": True,
        "code": code,
        "message": message,
        "result": _serialize(result),
        "task": _serialize(task),
        "challenge": _serialize(challenge),
        "errors": [_serialize(item) for item in (errors or [])],
        "meta": meta or {},
    }


def error_result(
    message: str,
    *,
    code: str = "ERROR",
    result: Any = None,
    task: Any = None,
    challenge: Any = None,
    errors: list[Any] | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """构造统一失败返回结构。"""
    return {
        "ok": False,
        "code": code,
        "message": message,
        "result": _serialize(result),
        "task": _serialize(task),
        "challenge": _serialize(challenge),
        "errors": [_serialize(item) for item in (errors or [])],
        "meta": meta or {},
    }
