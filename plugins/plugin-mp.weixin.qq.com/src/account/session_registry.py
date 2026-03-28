from __future__ import annotations

from typing import Any

from account.runtime import RuntimeAccountState
from common.models import AccountContext


class AccountSessionRegistry:
    """运行时账号与临时会话注册表。"""

    def __init__(self) -> None:
        """初始化空的账号状态表。"""
        self._states: dict[str, RuntimeAccountState] = {}
        self._active_account_id: str = ""

    def activate(self, account_context: AccountContext) -> RuntimeAccountState:
        """激活指定账号，并返回对应的运行时状态对象。"""
        state = self._states.get(account_context.account_id)
        if state is None:
            state = RuntimeAccountState(account_context=account_context)
            self._states[account_context.account_id] = state
        else:
            state.account_context = account_context
        self._active_account_id = account_context.account_id
        return state

    def get(self, account_id: str) -> RuntimeAccountState | None:
        """按账号 ID 获取运行时状态。"""
        return self._states.get(account_id)

    def get_active(self) -> RuntimeAccountState | None:
        """获取当前激活账号的运行时状态。"""
        if not self._active_account_id:
            return None
        return self._states.get(self._active_account_id)

    def list_states(self) -> list[dict[str, Any]]:
        """列出当前进程中已注册的所有账号会话摘要。"""
        result: list[dict[str, Any]] = []
        for account_id, state in self._states.items():
            result.append(
                {
                    "account_id": account_id,
                    "display_name": state.account_context.display_name,
                    "browser_session_id": state.browser_session_id,
                    "active": account_id == self._active_account_id,
                }
            )
        return result

    def clear(self, account_id: str) -> bool:
        """清理指定账号对应的运行时会话。"""
        removed = self._states.pop(account_id, None) is not None
        if self._active_account_id == account_id:
            self._active_account_id = ""
        return removed
