from __future__ import annotations

from typing import Any


class CookieStore:
    """Runtime helper for cookie import/export.

    # TODO: add cookie parsing, expiry validation, and browser import/export.
    """

    def load(self, payload: dict[str, Any]) -> str:
        """从请求载荷中提取 Cookie 字符串。"""
        return str(payload.get("cookie") or "").strip()
