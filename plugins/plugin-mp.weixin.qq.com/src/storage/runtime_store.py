from __future__ import annotations

from typing import Any


class RuntimeStore:
    def __init__(self) -> None:
        """初始化运行时键值缓存。"""
        self._values: dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        """按键读取运行时缓存。"""
        return self._values.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """写入运行时缓存。"""
        self._values[key] = value

    def delete(self, key: str) -> None:
        """删除指定键对应的缓存。"""
        self._values.pop(key, None)
