"""Test Message Generator Plugin - A plugin for testing the message notification system."""

from __future__ import annotations

import random
from typing import Any
from uuid import uuid4

# Handle import from both plugin context and direct execution
try:
    from src.shared_queue import SharedMessageQueue, get_shared_queue, _new_message_id, _new_timestamp
except ImportError:
    from shared_queue import SharedMessageQueue, get_shared_queue, _new_message_id, _new_timestamp


class TestMessageGeneratorPlugin:
    """A test plugin that generates various types of messages for testing the platform message system.

    This plugin uses a shared file-based message queue, allowing messages added via
    the web console to be visible when the platform polls the plugin.
    """

    def __init__(self) -> None:
        """Initialize the plugin with a shared message queue."""
        self._queue: SharedMessageQueue = get_shared_queue()

    def get_manifest(self) -> dict[str, Any]:
        """Return plugin manifest information."""
        return {
            "id": "plugin-test-message-generator",
            "platform": "test.local",
            "version": "0.1.0",
            "entry": "src/plugin.py",
        }

    def get_capabilities(self) -> dict[str, Any]:
        """Return plugin capabilities."""
        return {
            "auth_modes": [],
            "content_inputs": [],
            "publish_modes": [],
            "article_ops": [],
            "draft_ops": [],
            "asset_ops": [],
            "quota_ops": [],
            "analytics_ops": [],
            "challenge_types": [],
            "message_queue": {
                "poll": True,
                "ack": True,
                "action_callback": True,
            },
            "test_mode": True,
            "web_console": False,
        }

    def get_config_schema(self) -> dict[str, Any]:
        """Return plugin configuration schema."""
        return {
            "title": "Test Message Generator Config",
            "properties": {},
        }

    def get_account_schema(self) -> dict[str, Any]:
        """Return account context schema."""
        return {
            "title": "Test Account Schema",
            "properties": {
                "account_id": {"type": "string"},
            },
        }

    def get_style_templates(self) -> dict[str, Any]:
        """Return supported style templates."""
        return {
            "items": [],
            "active": None,
            "default_style_id": 0,
        }

    def validate_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate plugin configuration."""
        return {"valid": True}

    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate account context."""
        return {"valid": True, "account_id": payload.get("account_id", "test-account")}

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Activate an account."""
        return {"active": True, "account_id": payload.get("account_id", "test-account")}

    def get_active_account(self) -> dict[str, Any]:
        """Get the currently active account."""
        return {"active": True, "account_id": "test-account"}

    def get_session_state(self) -> dict[str, Any]:
        """Get current session state."""
        return {"active": True}

    def login(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Mock login - always succeeds."""
        return {"ok": True, "logged_in": True}

    def transform_content(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Mock content transform."""
        return {"ok": True, "html": "", "ast": {}}

    def get_publish_schema(self) -> dict[str, Any]:
        """Return publish schema."""
        return {"required": [], "properties": {}}

    def validate_publish_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate publish payload."""
        return {"valid": True}

    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Mock draft creation."""
        return {"ok": True, "draft_id": "test-draft"}

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Mock publish."""
        return {"ok": True, "publish_id": "test-publish"}

    def upload_asset(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Mock asset upload."""
        return {"ok": True, "asset_id": "test-asset"}

    def get_task(self, task_id: str) -> dict[str, Any]:
        """Mock task query."""
        return {"ok": True, "task_id": task_id, "status": "completed"}

    def resolve_challenge(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Mock challenge resolution."""
        return {"ok": True, "resolved": True}

    def generate_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Generate test messages with various types and levels.

        Args:
            payload: Optional configuration for message generation
                - count: Number of messages to generate (default: 3)
                - levels: List of levels to include (default: all)
                - categories: List of categories to include (default: all)
                - with_action: Whether to include action callbacks (default: True)

        Returns:
            Dict with generated message IDs and count.
        """
        payload = payload or {}
        count = payload.get("count", 3)
        allowed_levels = payload.get("levels") or ["info", "warning", "error", "success"]
        allowed_categories = payload.get("categories") or ["log", "auth", "publish"]
        with_action = payload.get("with_action", True)

        # Message templates for each level and category combination
        templates = {
            ("info", "log"): [
                ("系统日志", "常规日志记录", "这是一条常规的日志记录消息"),
                ("任务开始", "后台任务启动", "后台同步任务已开始执行"),
            ],
            ("info", "auth"): [
                ("登录提示", "会话状态变化", "检测到新的登录会话"),
                ("令牌刷新", "访问令牌更新", "访问令牌已自动刷新"),
            ],
            ("info", "publish"): [
                ("草稿保存", "草稿自动保存", "草稿已自动保存到云端"),
                ("素材上传", "图片上传完成", "正文图片已上传到素材库"),
            ],
            ("warning", "log"): [
                ("性能警告", "响应时间过长", "接口响应时间超过阈值 (>{ms}ms)", {"ms": random.randint(500, 2000)}),
                ("资源警告", "存储空间不足", "素材库存储空间使用率已达 {percent}%", {"percent": random.randint(70, 90)}),
            ],
            ("warning", "auth"): [
                ("登录即将过期", "会话即将失效", "登录会话将在 {minutes} 分钟后过期", {"minutes": random.randint(5, 30)}),
                ("异地登录提醒", "检测到新设备登录", "检测到来自 {ip} 的登录请求", {"ip": f"192.168.{random.randint(1,254)}.{random.randint(1,254)}"}),
            ],
            ("warning", "publish"): [
                ("发布受限", "配额即将用尽", "今日发布配额剩余 {count} 次", {"count": random.randint(1, 5)}),
                ("审核提醒", "内容需要审核", "发布内容可能需要人工审核"),
            ],
            ("error", "log"): [
                ("系统错误", "内部错误", "发生未预期的内部错误: {code}", {"code": f"ERR-{random.randint(1000, 9999)}"}),
                ("连接失败", "网络连接异常", "无法连接到外部服务: {service}", {"service": random.choice(["API服务", "存储服务", "认证服务"])}),
            ],
            ("error", "auth"): [
                ("登录失败", "认证失败", "用户名或密码错误"),
                ("令牌失效", "访问令牌已过期", "访问令牌已过期，请重新登录"),
                ("权限不足", "操作被拒绝", "当前账号没有执行此操作的权限"),
            ],
            ("error", "publish"): [
                ("发布失败", "内容发布失败", "发布过程中发生错误: {reason}", {"reason": random.choice(["网络超时", "服务不可用", "内容违规"])}),
                ("素材上传失败", "图片上传失败", "图片上传失败: {reason}", {"reason": random.choice(["文件过大", "格式不支持", "网络错误"])}),
            ],
            ("success", "log"): [
                ("操作完成", "任务执行成功", "后台任务已成功完成"),
                ("同步完成", "数据同步成功", "数据同步已完成，共处理 {count} 条记录", {"count": random.randint(10, 100)}),
            ],
            ("success", "auth"): [
                ("登录成功", "认证成功", "已成功登录到平台"),
                ("令牌获取成功", "访问令牌已获取", "访问令牌已成功获取"),
            ],
            ("success", "publish"): [
                ("发布成功", "内容已发布", "文章已成功发布到平台"),
                ("草稿创建成功", "草稿已保存", "草稿已成功保存，草稿ID: {id}", {"id": f"draft-{uuid4().hex[:8]}"}),
            ],
        }

        generated_ids = []
        counter = self._queue.get_counter()

        for _ in range(count):
            level = random.choice(allowed_levels)
            category = random.choice(allowed_categories)
            key = (level, category)

            if key in templates:
                template = random.choice(templates[key])
                title = template[0]
                code = template[1]
                message = template[2]
                detail_data = template[3] if len(template) > 3 else {}

                # Format message with data
                try:
                    message = message.format(**detail_data)
                except (KeyError, ValueError):
                    pass

                counter += 1
                message_id = _new_message_id()

                msg = {
                    "message_id": message_id,
                    "plugin_id": "plugin-test-message-generator",
                    "account_id": "test-account",
                    "task_id": f"task-{counter}",
                    "level": level,
                    "category": category,
                    "code": code,
                    "title": title,
                    "message": message,
                    "detail": f"[测试消息 #{counter}] 用于验证消息中心功能",
                    "created_at": _new_timestamp(),
                    "status": "pending",
                    "source": "random",  # Mark as randomly generated
                    "display": {
                        "channel": "notification" if level in ("error", "warning") else "toast",
                        "sticky": level == "error",
                        "priority": "high" if level == "error" else ("medium" if level == "warning" else "low"),
                    },
                    "raw": {
                        "source": "random_generator",
                        "test_counter": counter,
                        "generated_at": _new_timestamp(),
                    },
                }

                # Add action callback for some messages
                if with_action and random.random() < 0.3:
                    action_type = random.choice(["retry", "view", "dismiss"])
                    if action_type == "retry":
                        msg["action"] = {
                            "label": "重试",
                            "callback_name": "retry_operation",
                            "callback_payload": {
                                "operation": "test_retry",
                                "message_id": message_id,
                            },
                        }
                    elif action_type == "view":
                        msg["action"] = {
                            "label": "查看详情",
                            "callback_name": "open_detail_page",
                            "callback_payload": {
                                "page": "test_detail",
                                "message_id": message_id,
                            },
                        }
                    else:
                        msg["action"] = {
                            "label": "忽略",
                            "callback_name": "dismiss_message",
                            "callback_payload": {
                                "message_id": message_id,
                            },
                        }

                self._queue.add_message(msg)
                generated_ids.append(message_id)

        return {
            "ok": True,
            "generated_count": len(generated_ids),
            "message_ids": generated_ids,
            "total_messages": self._queue.get_count(),
        }

    def create_custom_message(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Create a custom message with specific content blocks.

        Args:
            payload: Configuration for the custom message
                - title: Message title (required)
                - message: Message summary text (required)
                - level: Message level - info/warning/error/success (default: info)
                - category: Message category - log/auth/publish/quota (default: log)
                - qr_image_base64: Base64 encoded QR code image (optional)
                - qr_title: QR section title (default: "扫码验证")
                - qr_expires_at: QR code expiration timestamp in ISO format (optional, default: 5 minutes from now)
                - flow_steps: List of custom flow steps (optional)
                    - title: Step title
                    - description: Step description
                    - state: completed/active/waiting/failed
                    - time_text: Time text (optional)
                    - badge_label: Badge label (optional)
                    - hint_text: Hint text (optional)
                    - hint_tone: Hint tone (optional)
                - error_title: Error section title (optional)
                - error_subtitle: Error section subtitle (optional)
                - error_lines: List of error detail lines (optional)

        Returns:
            Dict with created message ID.
        """
        payload = payload or {}

        title = payload.get("title", "自定义测试消息")
        message = payload.get("message", "这是一条自定义的测试消息")
        level = payload.get("level", "info")
        category = payload.get("category", "log")

        # QR code configuration
        qr_image_base64 = payload.get("qr_image_base64", "")
        qr_title = payload.get("qr_title", "扫码验证")
        # Support both qr_expires_at (ISO timestamp) and qr_expires_in_seconds (relative seconds)
        qr_expires_at = payload.get("qr_expires_at")
        qr_expires_in_seconds = payload.get("qr_expires_in_seconds")
        if not qr_expires_at and qr_image_base64:
            from datetime import datetime, timedelta, timezone
            if qr_expires_in_seconds is not None:
                # Use the provided seconds to calculate expiration
                try:
                    seconds = int(qr_expires_in_seconds)
                    qr_expires_at = (datetime.now(timezone.utc) + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%S")
                except (ValueError, TypeError):
                    # Fallback to default 5 minutes
                    qr_expires_at = (datetime.now(timezone.utc) + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S")
            else:
                # Default QR expiration: 5 minutes from now
                qr_expires_at = (datetime.now(timezone.utc) + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S")

        # Custom flow steps
        flow_steps = payload.get("flow_steps", [])

        # Error section
        error_title = payload.get("error_title", "")
        error_subtitle = payload.get("error_subtitle", "")
        error_lines = payload.get("error_lines", [])

        # Determine which blocks to include based on provided data
        include_qr = bool(qr_image_base64)
        include_flow = bool(flow_steps)
        include_error = bool(error_title or error_lines)

        counter = self._queue.get_counter() + 1
        message_id = _new_message_id()

        msg = {
            "message_id": message_id,
            "plugin_id": "plugin-test-message-generator",
            "account_id": "test-account",
            "task_id": f"task-{counter}",
            "level": level,
            "category": category,
            "code": f"CUSTOM_{level.upper()}",
            "title": title,
            "message": message,
            "detail": "",
            "created_at": _new_timestamp(),
            "status": "pending",
            "source": "custom",
            "display": {
                "channel": "notification" if level in ("error", "warning") else "toast",
                "sticky": level == "error",
                "priority": "high" if level == "error" else ("medium" if level == "warning" else "low"),
            },
            # Custom blocks configuration
            "blocks": {
                "qr": include_qr,
                "flow": include_flow,
                "error": include_error,
                "qr_image_base64": qr_image_base64,
                "qr_title": qr_title,
                "qr_expires_at": qr_expires_at,
                "flow_steps": flow_steps,
                "error_title": error_title,
                "error_subtitle": error_subtitle,
                "error_lines": error_lines,
            },
            "raw": {
                "source": "custom_creator",
                "test_counter": counter,
                "generated_at": _new_timestamp(),
            },
        }

        # Add action callback
        if include_error:
            msg["action"] = {
                "label": "重试",
                "callback_name": "retry_operation",
                "callback_payload": {
                    "operation": "custom_retry",
                    "message_id": message_id,
                },
            }

        self._queue.add_message(msg)

        return {
            "ok": True,
            "message_id": message_id,
            "total_messages": self._queue.get_count(),
        }

    def clear_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Clear all messages from the queue.

        Args:
            payload: Optional payload (not used)

        Returns:
            Dict with cleared message count.
        """
        count = self._queue.clear()
        return {
            "ok": True,
            "cleared_count": count,
        }

    def delete_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Delete specific messages from the queue.

        Args:
            payload: Dict with message_ids to delete

        Returns:
            Dict with deleted count.
        """
        payload = payload or {}
        message_ids = list(payload.get("message_ids") or [])

        deleted_count = 0
        for message_id in message_ids:
            if self._queue.delete_message(message_id):
                deleted_count += 1

        return {
            "ok": True,
            "deleted_count": deleted_count,
            "deleted_message_ids": message_ids[:deleted_count],
        }

    def poll_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Poll messages from the queue.

        Args:
            payload: Poll options
                - cursor: Cursor for pagination
                - limit: Maximum number of messages to return (default: 10)
                - levels: Filter by levels
                - categories: Filter by categories
                - auto_generate: Auto-generate messages if queue is empty (default: False)

        Returns:
            Dict with messages and pagination info.
        """
        payload = payload or {}
        cursor = payload.get("cursor")
        limit = payload.get("limit", 10)
        levels = set(payload.get("levels") or [])
        categories = set(payload.get("categories") or [])
        auto_generate = payload.get("auto_generate", False)

        # Get all messages from shared queue
        messages = self._queue.get_messages()

        # Auto-generate messages if queue is empty
        if auto_generate and len(messages) == 0:
            self.generate_messages({"count": random.randint(3, 6)})
            messages = self._queue.get_messages()

        # Filter messages
        filtered = []
        for msg in messages:
            if levels and msg.get("level") not in levels:
                continue
            if categories and msg.get("category") not in categories:
                continue
            filtered.append(msg)

        # Sort by created_at (newest first)
        filtered.sort(key=lambda x: x.get("created_at", ""), reverse=True)

        # Handle cursor-based pagination
        start_idx = 0
        if cursor:
            try:
                start_idx = int(cursor)
            except (ValueError, TypeError):
                start_idx = 0

        end_idx = start_idx + limit
        page_messages = filtered[start_idx:end_idx]
        has_more = end_idx < len(filtered)
        next_cursor = str(end_idx) if has_more else cursor

        return {
            "ok": True,
            "messages": page_messages,
            "next_cursor": next_cursor,
            "has_more": has_more,
            "queue_state": {
                "pending_count": len([m for m in messages if m.get("status") == "pending"]),
                "total_count": len(messages),
                "working": False,
            },
        }

    def ack_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Acknowledge messages.

        Args:
            payload: Acknowledgment options
                - message_ids: List of message IDs to acknowledge
                - status: New status (acknowledged, dismissed, etc.)

        Returns:
            Dict with acknowledged message IDs.
        """
        payload = payload or {}
        message_ids = list(payload.get("message_ids") or [])
        status = str(payload.get("status") or "acknowledged").strip().lower()

        acknowledged = self._queue.update_status(message_ids, status)

        return {
            "ok": True,
            "acknowledged_message_ids": acknowledged,
            "status": status,
        }

    def invoke_action_callback(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Invoke an action callback from a message.

        Args:
            payload: Callback options
                - callback_name: Name of the callback to invoke
                - callback_payload: Payload for the callback

        Returns:
            Dict with callback result.
        """
        callback_name = payload.get("callback_name", "")
        callback_payload = payload.get("callback_payload", {})

        # Handle known callbacks
        if callback_name == "retry_operation":
            return {
                "ok": True,
                "action_type": "api_call",
                "result": {
                    "message": "重试操作已执行",
                    "operation": callback_payload.get("operation", "unknown"),
                },
            }
        elif callback_name == "open_detail_page":
            return {
                "ok": True,
                "action_type": "open_page",
                "target": {
                    "page_id": "test_detail",
                    "title": "测试消息详情",
                    "open_mode": "modal",
                    "route": "/plugins/plugin-test-message-generator/detail",
                    "url": "http://127.0.0.1:5000/test/detail",
                },
            }
        elif callback_name == "dismiss_message":
            # Dismiss the message
            message_id = callback_payload.get("message_id")
            if message_id:
                self._queue.update_status([message_id], "dismissed")
            return {
                "ok": True,
                "action_type": "dismiss",
                "result": {
                    "message": "消息已忽略",
                    "message_id": message_id,
                },
            }
        elif callback_name == "refresh_qr":
            # Refresh QR code for a message
            message_id = callback_payload.get("message_id")
            return {
                "ok": True,
                "action_type": "update_resource",
                "resource_type": "qr_code",
                "qr_data": {
                    "image_base64": self._generate_test_qr_base64(message_id),
                    "expires_in_seconds": 300,
                },
                "result": {
                    "message": "二维码已刷新",
                    "message_id": message_id,
                },
            }
        elif callback_name == "refresh_resource":
            # Generic resource refresh
            resource_type = callback_payload.get("resource_type", "qr_code")
            message_id = callback_payload.get("message_id")
            if resource_type == "qr_code":
                return {
                    "ok": True,
                    "action_type": "update_resource",
                    "resource_type": "qr_code",
                    "qr_data": {
                        "image_base64": self._generate_test_qr_base64(message_id),
                        "expires_in_seconds": 300,
                    },
                }
            return {
                "ok": False,
                "error": f"Unknown resource type: {resource_type}",
            }
        else:
            return {
                "ok": False,
                "error": f"Unknown callback: {callback_name}",
            }

    def _generate_test_qr_base64(self, seed: str | None = None) -> str:
        """Generate a test QR code image as base64.

        This creates a simple placeholder QR code image for testing.
        In a real plugin, this would generate an actual QR code.

        Args:
            seed: Optional seed for generating different QR codes

        Returns:
            Base64 encoded PNG image data
        """
        import base64
        from io import BytesIO

        try:
            # Try to use qrcode library if available
            import qrcode
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(f"test://refresh?seed={seed or uuid4().hex[:8]}&t={_new_timestamp()}")
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")

            buffer = BytesIO()
            img.save(buffer, format="PNG")
            return base64.b64encode(buffer.getvalue()).decode("utf-8")
        except ImportError:
            # Fallback: return a small placeholder image
            # This is a 1x1 pixel PNG as a placeholder
            return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

    def create_web_app(self):
        """Create web app for standalone web console."""
        from web.app import create_web_app
        return create_web_app()


def get_plugin() -> TestMessageGeneratorPlugin:
    """Return plugin instance for the platform to load."""
    return TestMessageGeneratorPlugin()
