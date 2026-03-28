from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


def login_by_password(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """使用账号密码执行登录。

    # TODO: 当前尚未实现账号密码登录流程。
    """
    _ = payload or {}
    # TODO: implement username/password login flow.
    raise TodoNotImplementedError("TODO: password login is not implemented yet.")
