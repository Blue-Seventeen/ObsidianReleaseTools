from __future__ import annotations

from common.errors import TodoNotImplementedError


def not_implemented() -> None:
    """审核流占位入口。

    # TODO: 当前尚未实现送审、审批、状态轮询等审核能力。
    """
    # TODO: implement review workflow service.
    raise TodoNotImplementedError("TODO: review workflow service is not implemented yet.")
