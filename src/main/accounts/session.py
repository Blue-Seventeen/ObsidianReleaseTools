from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any

from src.main.accounts.models import AccountRecord, ActiveAccountPointer


def build_active_account_summary(
    record: AccountRecord | None,
    activation: ActiveAccountPointer | None = None,
) -> dict[str, Any]:
    if record is None:
        return {"active": False}

    summary = {
        "active": activation is not None,
        "plugin_id": record.plugin_id,
        "account_id": record.account_id,
        "display_name": record.display_name,
        "is_default": record.is_default,
        "session_summary": deepcopy(record.session_summary),
    }
    if activation is not None:
        summary["activated_at"] = activation.activated_at
    return summary


def extract_session_summary(payload: Mapping[str, Any] | None) -> dict[str, Any]:
    if not payload:
        return {}

    for key in ("session_summary", "session_state", "state"):
        value = payload.get(key)
        if isinstance(value, Mapping):
            return deepcopy(dict(value))

    return deepcopy(dict(payload))
