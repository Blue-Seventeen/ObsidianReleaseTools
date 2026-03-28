from __future__ import annotations

from common.errors import TodoNotImplementedError


def delete_article(article_id: str, mode: str = "api") -> dict[str, object]:
    """删除文章。

    # TODO: 当前尚未打通 API 或自动化删除流程。
    """
    _ = mode
    if not str(article_id).strip():
        raise ValueError("article_id is required")
    # TODO: implement article deletion via API or browser automation.
    raise TodoNotImplementedError("TODO: delete_article() is not implemented yet.")
