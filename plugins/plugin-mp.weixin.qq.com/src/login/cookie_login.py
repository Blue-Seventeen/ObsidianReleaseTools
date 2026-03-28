from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


def login_by_cookie(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """使用 Cookie 执行登录。

    # TODO: 当前尚未实现 Cookie 注入登录流程。
    """
    _ = payload or {}
    # TODO: implement cookie injection login for mp.weixin.qq.com.
    raise TodoNotImplementedError("TODO: cookie login is not implemented yet.")
