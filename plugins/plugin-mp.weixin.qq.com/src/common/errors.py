from __future__ import annotations


class PluginError(Exception):
    """Base plugin error with a stable machine-readable code."""

    def __init__(self, message: str, *, code: str = "PLUGIN_ERROR") -> None:
        """创建带错误码的插件异常。"""
        super().__init__(message)
        self.code = code


class TodoNotImplementedError(PluginError):
    """Raised for template capabilities that are intentionally not implemented yet."""

    def __init__(self, message: str) -> None:
        """创建一个标准的 TODO 未实现异常。"""
        super().__init__(message, code="TODO_NOT_IMPLEMENTED")
