from __future__ import annotations

from typing import Any


class LoginErrorQueue:
    def __init__(self) -> None:
        """初始化登录错误队列。"""
        self._errors: list[dict[str, Any]] = []

    def push(self, message: str, *, code: str = "LOGIN_ERROR") -> None:
        """向错误队列追加一条错误。"""
        self._errors.append({"code": code, "message": message})

    def list(self) -> list[dict[str, Any]]:
        """返回当前错误队列快照。"""
        return list(self._errors)

    def clear(self) -> None:
        """清空错误队列。"""
        self._errors.clear()
