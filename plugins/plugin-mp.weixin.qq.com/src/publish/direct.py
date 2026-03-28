from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


def publish_direct(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """直接正式发布。

    # TODO: 当前尚未打通正式发布接口。
    """
    _ = payload or {}
    # TODO: implement direct publish via OpenAPI for supported accounts.
    raise TodoNotImplementedError("TODO: direct publish is not implemented yet.")
