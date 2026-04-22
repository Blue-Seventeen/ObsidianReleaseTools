from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


class ArticlePlatformPlugin:
    """Base class for article platform plugins."""

    def get_manifest(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_manifest()")

    def get_capabilities(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_capabilities()")

    def get_config_schema(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_config_schema()")

    def get_account_schema(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_account_schema()")

    def get_style_templates(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_style_templates()")

    def validate_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement validate_config()")

    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement validate_account_context()")

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement activate_account()")

    def get_active_account(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_active_account()")

    def get_session_state(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_session_state()")

    def login(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement login()")

    def transform_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement transform_content()")

    def get_publish_schema(self) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_publish_schema()")

    def validate_publish_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement validate_publish_payload()")

    def upload_asset(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement upload_asset()")

    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement create_draft()")

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement publish()")

    def get_task(self, task_id: str) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement get_task()")

    def resolve_challenge(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement resolve_challenge()")

    def poll_messages(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement poll_messages()")

    def ack_messages(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement ack_messages()")

    def invoke_action_callback(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise TodoNotImplementedError("TODO: implement invoke_action_callback()")

    def create_web_app(self):
        raise TodoNotImplementedError("TODO: implement create_web_app()")
