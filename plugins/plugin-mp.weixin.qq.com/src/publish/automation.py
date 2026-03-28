from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


def publish_by_automation(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """通过浏览器自动化完成发布。

    # TODO: 当前尚未实现扫码确认、人工确认等自动化流程。
    """
    _ = payload or {}
    # TODO: implement browser automation publish flow, including qrcode/manual confirmation steps.
    raise TodoNotImplementedError("TODO: automation publish flow is not implemented yet.")
