from __future__ import annotations

from typing import Any, Mapping

from src.main.plugin_manager.message_bridge import PluginMessageBridge
from src.main.publish.orchestrator import PublishOrchestrator
from src.main.publish.repository import PublishRepository


class PublishService:
    """Stable service facade for publish tasks and plugin-message bridge operations."""

    def __init__(self, plugin_provider: Any, repository: PublishRepository | None = None) -> None:
        self.repository = repository or PublishRepository()
        self.orchestrator = PublishOrchestrator(plugin_provider, repository=self.repository)
        self.message_bridge = PluginMessageBridge(plugin_provider)

    def create_publish_task(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self.orchestrator.create_publish_task(payload)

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
        return self.orchestrator.continue_challenge(task_id, payload)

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

    def ack_plugin_messages(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return self.message_bridge.ack_plugin_messages(payload)

    def invoke_action_callback(self, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return self.message_bridge.invoke_action_callback(payload)


__all__ = ["PublishService"]
