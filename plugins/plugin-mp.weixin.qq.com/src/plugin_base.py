from __future__ import annotations

from typing import Any

from common.errors import TodoNotImplementedError


class ArticlePlatformPlugin:
    """文章平台插件模板基类。

    所有平台插件都应尽量遵循这组标准接口。
    """

    def get_manifest(self) -> dict[str, Any]:
        """返回插件清单信息。"""
        raise TodoNotImplementedError("TODO: implement get_manifest()")

    def get_capabilities(self) -> dict[str, Any]:
        """返回插件能力声明。"""
        raise TodoNotImplementedError("TODO: implement get_capabilities()")

    def get_config_schema(self) -> dict[str, Any]:
        """返回插件级配置字段定义。"""
        raise TodoNotImplementedError("TODO: implement get_config_schema()")

    def get_account_schema(self) -> dict[str, Any]:
        """返回账号上下文字段定义。"""
        raise TodoNotImplementedError("TODO: implement get_account_schema()")

    def validate_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        """校验插件级配置。"""
        raise TodoNotImplementedError("TODO: implement validate_config()")

    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]:
        """校验账号上下文。"""
        raise TodoNotImplementedError("TODO: implement validate_account_context()")

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        """激活当前账号。"""
        raise TodoNotImplementedError("TODO: implement activate_account()")

    def get_active_account(self) -> dict[str, Any]:
        """获取当前激活账号摘要。"""
        raise TodoNotImplementedError("TODO: implement get_active_account()")

    def get_session_state(self) -> dict[str, Any]:
        """获取当前运行时会话状态。"""
        raise TodoNotImplementedError("TODO: implement get_session_state()")

    def login(self, payload: dict[str, Any]) -> dict[str, Any]:
        """执行登录。"""
        raise TodoNotImplementedError("TODO: implement login()")

    def transform_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        """转换正文内容到目标平台格式。"""
        raise TodoNotImplementedError("TODO: implement transform_content()")

    def get_publish_schema(self) -> dict[str, Any]:
        """返回发布表单结构定义。"""
        raise TodoNotImplementedError("TODO: implement get_publish_schema()")

    def validate_publish_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        """校验发布参数。"""
        raise TodoNotImplementedError("TODO: implement validate_publish_payload()")

    def upload_asset(self, payload: dict[str, Any]) -> dict[str, Any]:
        """上传素材。"""
        raise TodoNotImplementedError("TODO: implement upload_asset()")

    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """创建草稿。"""
        raise TodoNotImplementedError("TODO: implement create_draft()")

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]:
        """执行发布。"""
        raise TodoNotImplementedError("TODO: implement publish()")

    def get_task(self, task_id: str) -> dict[str, Any]:
        """查询任务状态。"""
        raise TodoNotImplementedError("TODO: implement get_task()")

    def resolve_challenge(self, payload: dict[str, Any]) -> dict[str, Any]:
        """处理挑战流程。"""
        raise TodoNotImplementedError("TODO: implement resolve_challenge()")

    def poll_messages(self, payload: dict[str, Any]) -> dict[str, Any]:
        """轮询插件运行时消息队列。"""
        raise TodoNotImplementedError("TODO: implement poll_messages()")

    def ack_messages(self, payload: dict[str, Any]) -> dict[str, Any]:
        """确认、解决或忽略插件消息。"""
        raise TodoNotImplementedError("TODO: implement ack_messages()")

    def invoke_action_callback(self, payload: dict[str, Any]) -> dict[str, Any]:
        """执行消息携带的操作页面回调。"""
        raise TodoNotImplementedError("TODO: implement invoke_action_callback()")

    def create_web_app(self):
        """创建本地 Web 应用。"""
        raise TodoNotImplementedError("TODO: implement create_web_app()")
