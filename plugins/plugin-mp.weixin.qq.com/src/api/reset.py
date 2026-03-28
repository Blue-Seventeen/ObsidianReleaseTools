from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


def reset_api_quota(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """重置接口配额。

    # TODO: 当前平台尚未接通配额重置流程。
    """
    _ = payload or {}
    # TODO: implement OpenAPI quota reset when the target platform supports it.
    raise TodoNotImplementedError("TODO: reset_api_quota() is not implemented yet.")
