from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


def update_article(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """更新文章内容或元信息。

    # TODO: 当前尚未实现文章更新能力。
    """
    _ = payload or {}
    # TODO: implement article update with modification-limit awareness.
    raise TodoNotImplementedError("TODO: update_article() is not implemented yet.")
