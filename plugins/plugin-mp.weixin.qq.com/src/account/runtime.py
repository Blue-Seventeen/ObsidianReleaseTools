from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from common.models import AccountContext


@dataclass
class RuntimeAccountState:
    account_context: AccountContext
    browser_session_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
