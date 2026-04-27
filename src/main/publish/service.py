from __future__ import annotations

from typing import Any, Mapping

from src.main.publish.db_repository import PublishDBRepository
from src.main.publish.message_store import PluginMessageDBStore
from src.main.plugin_manager.message_bridge import PluginMessageBridge
from src.main.publish.orchestrator import PublishOrchestrator


class PublishService:
    """Stable service facade for publish tasks and plugin-message bridge operations.

    This service now uses persistent storage (SQLite) for all publish tasks and
    plugin messages, ensuring data survives process restarts.

    The persistent repository consumes the shared repo context selector to
    determine which repository's runtime.db to use.
    """

    def __init__(
        self,
        plugin_provider: Any,
        repository: PublishDBRepository | None = None,
        message_store: PluginMessageDBStore | None = None,
        browser_provider: Any | None = None,
    ) -> None:
        self.repository = repository or PublishDBRepository()
        self.orchestrator = PublishOrchestrator(
            plugin_provider,
            repository=self.repository,
            browser_provider=browser_provider,
        )
        self.message_bridge = PluginMessageBridge(
            plugin_provider,
            repository=message_store or PluginMessageDBStore(),
            runtime_context_factory=self.orchestrator.build_runtime_context,
        )

    def create_publish_task(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        result = self.orchestrator.create_publish_task(payload)
        self._poll_messages_for_publish_result(result)
        return result

    def create_task(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self.create_publish_task(payload)

    def get_task(self, task_id: str, *, refresh: bool = False) -> dict[str, Any]:
        return self.orchestrator.get_task(task_id, refresh=refresh)

    def list_tasks(self) -> dict[str, Any]:
        return {
            "ok": True,
            "tasks": [task.to_dict() for task in self.repository.list_tasks()],
        }

    def list_records(self, task_id: str | None = None) -> dict[str, Any]:
        records = self.repository.list_records(task_id=task_id)
        return {
            "ok": True,
            "records": [record.to_dict() for record in records],
        }

    def continue_challenge(self, task_id: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        result = self.orchestrator.continue_challenge(task_id, payload)
        self._poll_messages_for_publish_result(result)
        return result

    def list_plugin_messages(
        self,
        *,
        plugin_id: str | None = None,
        account_id: str | None = None,
        task_id: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        return self.message_bridge.list_messages(
            plugin_id=plugin_id,
            account_id=account_id,
            task_id=task_id,
            status=status,
        )

    def poll_plugin_messages(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return self.message_bridge.poll_plugin_messages(payload)

    def poll_all_plugin_messages(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Poll messages from all loaded plugins.

        This is a convenience method that polls all plugins and stores
        their messages in the platform message store.

        Args:
            payload: Optional parameters (account_id, task_id, levels)

        Returns:
            Dict with aggregated results from all plugins.
        """
        return self.message_bridge.poll_all_plugins(payload)

    def ack_plugin_messages(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return self.message_bridge.ack_plugin_messages(payload)

    def invoke_action_callback(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return self.message_bridge.invoke_action_callback(payload)

    def _poll_messages_for_publish_result(self, result: Mapping[str, Any] | None) -> None:
        if not isinstance(result, Mapping):
            return
        task = result.get("task")
        if not isinstance(task, Mapping):
            return
        plugin_id = str(task.get("plugin_id") or "").strip()
        if not plugin_id:
            return
        payload = {
            "plugin_id": plugin_id,
            "account_id": str(task.get("account_id") or "").strip(),
            "task_id": str(task.get("task_id") or "").strip(),
        }
        try:
            self.message_bridge.poll_plugin_messages(payload)
        except Exception:
            # Message sync is best-effort; publish task state is already persisted.
            return


__all__ = ["PublishService"]
