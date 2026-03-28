from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class BrowserSession:
    browser: Any
    home_tab: Any | None = None
