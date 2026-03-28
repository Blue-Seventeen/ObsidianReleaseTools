from __future__ import annotations

from common.errors import TodoNotImplementedError


def not_implemented() -> None:
    """评论管理占位入口。

    # TODO: 当前尚未实现评论查询、回复、删除能力。
    """
    # TODO: implement comment-management service.
    raise TodoNotImplementedError("TODO: comment service is not implemented yet.")
