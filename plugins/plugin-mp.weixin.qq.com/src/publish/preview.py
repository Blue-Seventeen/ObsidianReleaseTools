from __future__ import annotations

from typing import Any

from publish.validator import validate_publish_payload


def preview_publish(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """执行预发布检查。

    # TODO: 后续补齐标题、摘要、封面、作者、正文长度等完整规则校验。
    """
    validated = validate_publish_payload(payload)
    # TODO: add full publish preflight checks for title length, digest length, author length, content length, and cover constraints.
    return {
        "validated": True,
        "checks": validated,
        "warnings": ["TODO: 完整的预发布约束检查尚未实现。"],
    }
