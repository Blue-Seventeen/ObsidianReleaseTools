"""
Message Center API Implementation

Provides page data for the message center page.
Frozen at P4-L3 contract.

Also provides real message API endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from flask import Flask, request

from src.main.web.routes.utils import (
    api_error,
    api_success,
    get_json_payload,
    get_services,
    handle_route_errors,
)


def _level_to_tone(level: str) -> str:
    """Map message level to visual tone."""
    level_map = {
        "error": "red",
        "warning": "orange",
        "info": "blue",
        "success": "green",
    }
    return level_map.get(level, "gray")


def _level_to_icon(level: str) -> str:
    """Map message level to icon name."""
    level_map = {
        "error": "error",
        "warning": "warning",
        "info": "info",
        "success": "success",
    }
    return level_map.get(level, "list")


def _map_plugin_message_to_frontend(message: dict[str, Any]) -> dict[str, Any]:
    """Convert internal plugin message to frontend format."""
    level = message.get("level", "info")
    is_unread = message.get("status") == "pending"
    created_at = message.get("created_at", "")
    plugin_id = message.get("plugin_id", "system")
    category = message.get("category", "log")
    blocks = message.get("blocks", {})

    # Build filters list based on level and status
    filters = [level]
    if is_unread:
        filters.append("unread")
    if category:
        filters.append(category)
    if plugin_id == "system":
        filters.append("system")

    # Format time text
    time_text = _format_time_text(created_at)

    # Format full datetime for detail view
    full_datetime = _format_full_datetime(created_at)

    # Build platform info
    platform_label = _get_platform_label(plugin_id)

    # Build flow steps based on category and level, or custom blocks
    if blocks.get("flow") and blocks.get("flow_steps"):
        flow_title = "任务流程追踪"
        flow_steps = _build_custom_flow_steps_from_data(blocks.get("flow_steps", []))
    else:
        flow_title, flow_steps = _build_flow_steps(category, level, created_at)

    # Build QR section for auth messages or custom blocks
    message_id = message.get("message_id", "")
    if blocks.get("qr"):
        qr_section = _build_custom_qr_section(blocks, message_id)
    elif category == "auth":
        qr_section = _build_qr_section(message)
    else:
        qr_section = None

    # Build error section for error messages or custom blocks
    if blocks.get("error"):
        error_section = _build_custom_error_section_from_data(blocks)
    elif level == "error":
        error_section = _build_error_section(message)
    else:
        error_section = None

    # Build detail section
    detail = {
        "statusBadge": {
            "label": "待处理" if is_unread else "已处理",
            "tone": "cyan" if is_unread else "green"
        },
        "headerTone": _level_to_tone(level),
        "headerIcon": _level_to_icon(level),
        "title": message.get("title", "系统消息"),
        "platform": {
            "label": platform_label,
            "tone": _get_platform_tone(plugin_id)
        },
        "occurredAt": full_datetime,
        "messageCode": message.get("message_id", message.get("code", "")),
        "qrSection": qr_section,
        "flowTitle": flow_title,
        "flowSteps": flow_steps,
        "errorSection": error_section,
        "actions": {
            "primaryLabel": "重试" if level == "error" else "确定",
            "secondaryLabel": "查看详情",
            "tertiaryLabel": "忽略"
        }
    }

    return {
        "id": message.get("message_id", ""),
        "title": message.get("title", "系统消息"),
        "summary": message.get("message", ""),
        "tone": _level_to_tone(level),
        "icon": _level_to_icon(level),
        "statusBadge": {
            "label": "错误" if level == "error" else "警告" if level == "warning" else "信息",
            "tone": _level_to_tone(level)
        },
        "unread": is_unread,
        "filters": filters,
        "platformTags": [
            {"label": platform_label, "tone": _get_platform_tone(plugin_id)}
        ],
        "timeText": time_text,
        "highlightText": None,
        "highlightTone": None,
        "detail": detail
    }


def _build_custom_flow_steps_from_data(steps_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build flow steps from custom data provided by user."""
    steps = []
    for step in steps_data:
        step_obj = {
            "state": step.get("state", "waiting"),
            "title": step.get("title", "步骤"),
            "description": step.get("description", ""),
        }
        if step.get("time_text"):
            step_obj["timeText"] = step.get("time_text")
        if step.get("badge_label"):
            step_obj["badgeLabel"] = step.get("badge_label")
        if step.get("hint_text"):
            step_obj["hintText"] = step.get("hint_text")
            step_obj["hintTone"] = step.get("hint_tone", "yellow")
        steps.append(step_obj)
    return steps


def _build_custom_qr_section(blocks: dict[str, Any], message_id: str = "") -> dict[str, Any]:
    """Build QR section with custom image, checking resource store for updates.

    Args:
        blocks: The blocks dict containing QR configuration
        message_id: The message ID to look up resources for

    Returns:
        QR section dict for frontend rendering
    """
    # Check if there's a specific resource ID reference
    qr_resource_id = blocks.get("qr_resource_id")
    qr_image = blocks.get("qr_image_base64", "")
    qr_title = blocks.get("qr_title", "扫码验证")
    # Get expires_at from blocks first, then from resource store
    expires_at = blocks.get("qr_expires_at")

    # Priority: resource store > embedded data
    if message_id:
        try:
            from src.main.publish.message_store import PluginMessageResourceStore
            resource_store = PluginMessageResourceStore()

            if qr_resource_id:
                # Fetch specific resource by ID
                resource = resource_store.get_resource(qr_resource_id)
                if resource:
                    qr_image = resource.resource_data
                    qr_title = resource.metadata.get("title", qr_title)
                    # Use resource expires_at if not already set from blocks
                    if not expires_at:
                        expires_at = resource.expires_at
            else:
                # Fetch any QR resources for this message
                qr_resources = resource_store.get_resources_by_type(message_id, "qr_code")
                if qr_resources:
                    # Use the most recent QR resource
                    resource = qr_resources[-1]
                    qr_image = resource.resource_data
                    qr_title = resource.metadata.get("title", qr_title)
                    # Use resource expires_at if not already set from blocks
                    if not expires_at:
                        expires_at = resource.expires_at
        except Exception:
            pass  # Fall back to blocks data

    # Check if QR is expired
    is_expired = False
    if expires_at:
        try:
            from datetime import datetime, timezone
            # Handle both formats: with timezone (e.g., "2026-03-31T08:00:00+00:00")
            # and without timezone (e.g., "2026-03-31T08:00:00" - assume UTC)
            normalized = expires_at.replace("Z", "+00:00")
            expiry_time = datetime.fromisoformat(normalized)
            # If no timezone info, assume UTC
            if expiry_time.tzinfo is None:
                expiry_time = expiry_time.replace(tzinfo=timezone.utc)
            is_expired = datetime.now(timezone.utc) > expiry_time
        except Exception:
            pass

    section = {
        "title": qr_title,
        "instruction": "请扫描上方二维码完成验证",
        "expireText": _format_expire_text(expires_at) if expires_at else "二维码有效",
        "refreshLabel": "刷新二维码",
        "provider": "custom",
        "customImageBase64": qr_image,
        "isExpired": is_expired,
    }

    if expires_at:
        section["expiresAt"] = expires_at

    return section


def _build_custom_error_section_from_data(blocks: dict[str, Any]) -> dict[str, Any]:
    """Build error section from custom data."""
    return {
        "title": blocks.get("error_title", "错误详情"),
        "subtitle": blocks.get("error_subtitle", "发生错误"),
        "lines": blocks.get("error_lines", ["请查看详细信息"]),
    }


def _build_flow_steps(category: str, level: str, created_at: str) -> tuple[str | None, list[dict[str, Any]]]:
    """Build flow steps based on message category and level."""
    from datetime import datetime

    try:
        base_time = datetime.fromisoformat(created_at.replace("Z", "+00:00")) if created_at else datetime.now()
    except Exception:
        base_time = datetime.now()

    def time_offset(seconds: int) -> str:
        dt = base_time + __import__('datetime').timedelta(seconds=seconds)
        return dt.strftime("%H:%M:%S")

    if category == "publish":
        # 发布流程
        is_success = level == "success"
        is_failed = level == "error"
        is_pending = level == "info" or level == "warning"

        steps = [
            {
                "state": "completed",
                "title": "任务创建",
                "description": "文章已加入发布队列",
                "timeText": time_offset(0)
            },
            {
                "state": "completed",
                "title": "内容处理",
                "description": "格式转换完成，资源预处理成功",
                "timeText": time_offset(5)
            },
        ]

        if is_success:
            steps.extend([
                {
                    "state": "completed",
                    "title": "平台验证",
                    "description": "账号凭证验证通过",
                    "timeText": time_offset(10)
                },
                {
                    "state": "completed",
                    "title": "发布成功",
                    "description": "文章已成功发布到平台",
                    "timeText": time_offset(15),
                    "badgeLabel": "完成"
                }
            ])
        elif is_failed:
            steps.extend([
                {
                    "state": "completed",
                    "title": "平台验证",
                    "description": "账号凭证验证通过",
                    "timeText": time_offset(10)
                },
                {
                    "state": "failed",
                    "title": "发布失败",
                    "description": "发布过程中发生错误",
                    "timeText": time_offset(15)
                }
            ])
        else:
            steps.extend([
                {
                    "state": "active",
                    "title": "平台验证",
                    "description": "正在验证账号凭证",
                    "timeText": f"{time_offset(10)} - 进行中",
                    "badgeLabel": "当前"
                },
                {
                    "state": "waiting",
                    "title": "发布中",
                    "description": "等待验证通过后执行"
                }
            ])

        return "发布流程追踪", steps

    elif category == "auth":
        # 授权流程
        steps = [
            {
                "state": "completed",
                "title": "任务创建",
                "description": "检测到授权请求",
                "timeText": time_offset(0)
            },
            {
                "state": "completed",
                "title": "平台连接",
                "description": "已连接到平台服务",
                "timeText": time_offset(3)
            },
            {
                "state": "active",
                "title": "安全验证",
                "description": "等待管理员扫码确认操作",
                "timeText": f"{time_offset(5)} - 进行中",
                "badgeLabel": "当前",
                "hintText": "由于该账号开启了安全验证，需要管理员扫码确认",
                "hintTone": "yellow"
            },
            {
                "state": "waiting",
                "title": "完成授权",
                "description": "等待验证通过后完成"
            }
        ]
        return "授权流程追踪", steps

    elif category == "quota":
        # 配额流程
        steps = [
            {
                "state": "completed",
                "title": "配额检查",
                "description": "检测到配额不足",
                "timeText": time_offset(0)
            },
            {
                "state": "active",
                "title": "等待处理",
                "description": "需要升级配额或切换账号",
                "timeText": f"{time_offset(5)} - 待处理",
                "badgeLabel": "当前",
                "hintText": "建议升级配额或切换到其他账号继续发布"
            }
        ]
        return "配额状态追踪", steps

    elif category == "log":
        # 系统日志流程
        steps = [
            {
                "state": "completed" if level == "success" else "active",
                "title": "系统通知",
                "description": "系统消息已生成",
                "timeText": time_offset(0),
                "badgeLabel": level == "info" and "当前" or None
            }
        ]
        return None, steps

    # 默认：简单流程
    return None, []


def _build_qr_section(message: dict[str, Any]) -> dict[str, Any] | None:
    """Build QR code section for auth messages."""
    return {
        "title": "扫码验证",
        "instruction": "请使用对应平台 APP 扫描上方二维码",
        "expireText": "二维码将在 5:00 后过期",
        "refreshLabel": "刷新二维码",
        "provider": "wechat"
    }


def _get_platform_label(plugin_id: str) -> str:
    """Get human-readable platform label from plugin ID."""
    platform_map = {
        "plugin-mp.weixin.qq.com": "微信公众号",
        "plugin-zhihu.com": "知乎",
        "plugin-csdn.net": "CSDN",
        "plugin-juejin.cn": "掘金",
        "plugin-test-message-generator": "测试消息生成器",
    }
    return platform_map.get(plugin_id, plugin_id.replace("plugin-", "").replace(".com", "").replace(".net", "").replace(".cn", ""))


def _get_platform_tone(plugin_id: str) -> str:
    """Get platform color tone."""
    tone_map = {
        "plugin-mp.weixin.qq.com": "green",
        "plugin-zhihu.com": "blue",
        "plugin-csdn.net": "red",
        "plugin-juejin.cn": "blueLight",
        "plugin-test-message-generator": "purple",
    }
    return tone_map.get(plugin_id, "gray")


def _format_full_datetime(created_at: str) -> str:
    """Format ISO timestamp to full datetime string."""
    if not created_at:
        return "刚刚"

    try:
        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return created_at


def _format_time_text(created_at: str) -> str:
    """Format ISO timestamp to readable time text."""
    if not created_at:
        return "刚刚"

    try:
        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        now = datetime.now(dt.tzinfo)
        delta = now - dt

        if delta.seconds < 60:
            return "刚刚"
        if delta.seconds < 3600:
            return f"{delta.seconds // 60}分钟前"
        if delta.days < 1:
            return f"{delta.seconds // 3600}小时前"
        if delta.days < 7:
            return f"{delta.days}天前"
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return created_at


def _build_error_section(message: dict[str, Any]) -> dict[str, Any] | None:
    """Build error section from message detail."""
    detail_text = message.get("detail", "")
    if not detail_text:
        return None

    return {
        "title": message.get("title", "错误"),
        "subtitle": message.get("message", ""),
        "lines": [detail_text]
    }


def _calculate_qr_expiry() -> str:
    """Calculate QR code expiration time (5 minutes from now, in UTC)."""
    from datetime import timedelta, timezone
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    return expires.strftime("%Y-%m-%dT%H:%M:%S")


def _format_expire_text(expires_at: str | None) -> str:
    """Format expiration time as readable text."""
    if not expires_at:
        return "二维码长期有效"
    try:
        from datetime import timezone
        normalized = expires_at.replace("Z", "+00:00")
        expires = datetime.fromisoformat(normalized)
        # If no timezone info, assume UTC
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        delta = expires - now
        total_seconds = int(delta.total_seconds())
        if total_seconds <= 0:
            return "二维码已过期"
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"二维码将在 {minutes}:{seconds:02d} 后过期"
    except Exception:
        return "二维码将在 5:00 后过期"


def _get_messages_config(services: Any) -> dict[str, Any]:
    """Get messages configuration from messages.json.

    Args:
        services: Platform services container

    Returns:
        Dict with messages configuration, or empty dict on error.
    """
    try:
        from src.main.config.loader import load_config_payload
        return load_config_payload("messages.json")
    except Exception:
        pass
    return {}


def register_message_routes(app: Flask) -> None:
    """Register message center page routes."""

    # ========== Mock API (for frontend development) ==========

    @app.get("/api/mock/messages/page-data")
    def get_message_center_page_data():
        """Get message center page data matching V1 contract."""
        return api_success({
            "__comment": "V1 snapshot for message center page. Frozen at P4-L3.",
            "page": {
                "title": "消息中心",
                "subtitle": "查看系统通知、任务状态及异常告警",
                "listTitle": "消息列表",
                "markAllReadLabel": "全部已读",
                "clearAllLabel": "清空消息",
                "unreadSuffix": "条未读",
                "autoRefreshLabel": "自动刷新",
                "emptyText": "暂无消息"
            },
            "overviewCards": [
                {
                    "id": "all",
                    "label": "全部消息",
                    "value": "24",
                    "filterValue": "all",
                    "icon": "list",
                    "tone": "purple"
                },
                {
                    "id": "success",
                    "label": "发布成功",
                    "value": "8",
                    "filterValue": "success",
                    "icon": "success",
                    "tone": "green"
                },
                {
                    "id": "error",
                    "label": "发布失败",
                    "value": "3",
                    "filterValue": "error",
                    "icon": "error",
                    "tone": "red"
                },
                {
                    "id": "warning",
                    "label": "异常告警",
                    "value": "5",
                    "filterValue": "warning",
                    "icon": "warning",
                    "tone": "yellow"
                },
                {
                    "id": "quota",
                    "label": "配额不足",
                    "value": "2",
                    "filterValue": "quota",
                    "icon": "quota",
                    "tone": "orange"
                }
            ],
            "filters": {
                "defaultValue": "all",
                "items": [
                    {"value": "all", "label": "全部消息"},
                    {"value": "unread", "label": "未读消息"},
                    {"value": "success", "label": "发布成功"},
                    {"value": "error", "label": "发布失败"},
                    {"value": "auth", "label": "需要扫码"},
                    {"value": "system", "label": "系统通知"}
                ]
            },
            "messages": [
                {
                    "id": "msg-001",
                    "title": "知乎专栏发布成功",
                    "summary": "您的文章「Python入门指南」已成功发布到知乎专栏",
                    "tone": "green",
                    "icon": "success",
                    "statusBadge": {
                        "label": "成功",
                        "tone": "green"
                    },
                    "unread": True,
                    "filters": ["success", "publish"],
                    "platformTags": [
                        {"label": "知乎", "tone": "blue", "style": "icon"}
                    ],
                    "timeText": "5分钟前",
                    "highlightText": "新增 12 阅读",
                    "highlightTone": "cyan",
                    "detail": {
                        "statusBadge": {
                            "label": "已发布",
                            "tone": "green"
                        },
                        "headerTone": "green",
                        "headerIcon": "success",
                        "title": "文章发布成功",
                        "platform": {
                            "label": "知乎专栏",
                            "tone": "blue"
                        },
                        "occurredAt": "2024-01-15 14:30",
                        "messageCode": "MSG-2024-001",
                        "qrSection": None,
                        "flowTitle": "发布流程",
                        "flowSteps": [
                            {
                                "state": "completed",
                                "title": "提交任务",
                                "description": "用户提交发布任务",
                                "timeText": "14:25"
                            },
                            {
                                "state": "completed",
                                "title": "内容上传",
                                "description": "上传文章内容和封面",
                                "timeText": "14:26"
                            },
                            {
                                "state": "completed",
                                "title": "发布成功",
                                "description": "文章成功发布到平台",
                                "timeText": "14:30",
                                "badgeLabel": "新增 12 阅读"
                            }
                        ],
                        "errorSection": None,
                        "actions": {
                            "primaryLabel": "重试任务",
                            "secondaryLabel": "查看原文",
                            "tertiaryLabel": "忽略"
                        }
                    }
                }
            ],
            "interactionText": {
                "loadingText": "消息数据加载中...",
                "clearConfirm": "确定要清空所有消息吗？此操作不可恢复。",
                "deleteConfirm": "确定要删除这条消息吗？",
                "viewOriginalHint": "伪后端仅用于测试前端渲染，这里没有真实原文地址。"
            },
            "meta": {
                "frozenAt": "P4-L3",
                "schemaVersion": "1.0.0"
            }
        })

    @app.post("/api/mock/messages/mark-all-read")
    def mock_mark_all_messages_read():
        """Mark all messages as read (mock endpoint)."""
        return api_success({
            "message": "全部消息已标记为已读"
        })

    @app.post("/api/mock/messages/clear")
    def mock_clear_all_messages():
        """Clear all messages (mock endpoint)."""
        return api_success({
            "message": "所有消息已清空"
        })

    @app.post("/api/mock/messages/<message_id>/retry")
    def mock_retry_message(message_id: str):
        """Retry a failed message/task (mock endpoint)."""
        return api_success({
            "message": f"消息 {message_id} 已重新加入队列",
            "statusBadge": {"label": "处理中", "tone": "cyan"},
            "timeText": "刚刚"
        })

    @app.post("/api/mock/messages/<message_id>/refresh-qr")
    def mock_refresh_qr_code(message_id: str):
        """Refresh QR code for auth messages (mock endpoint)."""
        refreshed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return api_success({
            "message": f"二维码已刷新",
            "expireText": "二维码将在 5:00 后过期",
            "refreshedAt": refreshed_at
        })

    @app.post("/api/mock/messages/<message_id>/dismiss")
    def mock_dismiss_message(message_id: str):
        """Dismiss a message (mock endpoint)."""
        return api_success({
            "message": f"消息 {message_id} 已忽略"
        })

    # ========== Real API (for frontend page load) ==========

    @app.get("/api/messages")
    @handle_route_errors(
        default_error_code="messages_list_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def get_message_center_data():
        """Get message center page data matching V1 contract.

        Returns complete page structure including:
        - page: Page metadata (title, subtitle, labels)
        - overviewCards: Summary statistics cards
        - filters: Filter configuration
        - messages: List of messages with full detail
        - interactionText: UI interaction labels
        - refreshIntervalSeconds: Auto-refresh interval in seconds
        """
        # Get real messages from plugin store
        services = get_services()
        publish_service = services.publish

        # First, poll all plugins to sync messages to platform store
        try:
            publish_service.poll_all_plugin_messages()
        except Exception as e:
            # Log but don't fail - we can still show existing messages
            import logging
            logging.getLogger(__name__).warning(f"Failed to poll plugin messages: {e}")

        result = publish_service.list_plugin_messages()

        # Build overview cards from real message data
        messages = result.get("messages", [])
        total_count = len(messages)
        unread_count = sum(1 for m in messages if m.get("status") == "pending")
        success_count = sum(1 for m in messages if m.get("level") == "success")
        error_count = sum(1 for m in messages if m.get("level") == "error")
        warning_count = sum(1 for m in messages if m.get("level") == "warning")
        # Count quota-related messages (from category or title)
        quota_count = sum(1 for m in messages if m.get("category") == "quota" or "配额" in m.get("title", ""))

        # Map real messages to frontend format
        frontend_messages = [_map_plugin_message_to_frontend(m) for m in messages]

        # Get configuration from messages.json
        config = _get_messages_config(services)
        page_config = config.get("page", {})
        refresh_config = config.get("refresh", {})
        interaction_config = config.get("interaction", {})
        filters_config = config.get("filters", {})

        # Return complete page structure
        return api_success({
            "page": {
                "title": page_config.get("title", "消息中心"),
                "subtitle": page_config.get("subtitle", "查看系统通知和平台消息"),
                "listTitle": page_config.get("list_title", "消息列表"),
                "markAllReadLabel": page_config.get("mark_all_read_label", "全部已读"),
                "clearAllLabel": page_config.get("clear_all_label", "清空消息"),
                "unreadSuffix": page_config.get("unread_suffix", "条未读"),
                "unreadCount": unread_count,
                "autoRefreshLabel": page_config.get("auto_refresh_label", "自动刷新"),
                "emptyText": page_config.get("empty_text", "暂无消息")
            },
            "overviewCards": [
                {
                    "id": "all",
                    "label": "全部消息",
                    "value": str(total_count),
                    "filterValue": "all",
                    "icon": "list",
                    "tone": "purple"
                },
                {
                    "id": "success",
                    "label": "发布成功",
                    "value": str(success_count),
                    "filterValue": "success",
                    "icon": "success",
                    "tone": "green"
                },
                {
                    "id": "error",
                    "label": "发布失败",
                    "value": str(error_count),
                    "filterValue": "error",
                    "icon": "error",
                    "tone": "red"
                },
                {
                    "id": "warning",
                    "label": "异常告警",
                    "value": str(warning_count),
                    "filterValue": "warning",
                    "icon": "warning",
                    "tone": "yellow"
                },
                {
                    "id": "quota",
                    "label": "配额不足",
                    "value": str(quota_count),
                    "filterValue": "quota",
                    "icon": "quota",
                    "tone": "orange"
                }
            ],
            "filters": {
                "defaultValue": filters_config.get("default_value", "all"),
                "items": filters_config.get("items", [
                    {"value": "all", "label": "全部消息"},
                    {"value": "unread", "label": "未读消息"},
                    {"value": "success", "label": "发布成功"},
                    {"value": "error", "label": "发布失败"},
                    {"value": "auth", "label": "需要扫码"},
                    {"value": "system", "label": "系统通知"}
                ])
            },
            "messages": frontend_messages,
            "refreshIntervalSeconds": refresh_config.get("interval_seconds", 10),
            "interactionText": {
                "loadingText": interaction_config.get("loading_text", "消息数据加载中..."),
                "clearConfirm": interaction_config.get("clear_confirm", "确定要清空所有消息吗？此操作不可恢复。"),
                "deleteConfirm": interaction_config.get("delete_confirm", "确定要删除这条消息吗？"),
                "viewOriginalHint": "伪后端仅用于测试前端渲染，这里没有真实原文地址。"
            },
            "meta": {
                "frozenAt": "P4-L3",
                "schemaVersion": "1.0.0"
            }
        })

    @app.post("/api/messages/poll")
    @handle_route_errors(
        default_error_code="message_poll_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def poll_plugin_messages():
        """Poll for new plugin messages.

        Request Body:
            plugin_id: Filter by plugin ID (optional)
            account_id: Filter by account ID (optional)
            task_id: Filter by task ID (optional)
            last_message_id: Poll for messages after this ID (optional)

        Returns:
            List of new messages since last poll
        """
        payload = get_json_payload()
        services = get_services()
        publish_service = services.publish

        result = publish_service.poll_plugin_messages(payload)
        return api_success(result)

    @app.post("/api/messages/poll-all")
    @handle_route_errors(
        default_error_code="message_poll_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def poll_all_plugin_messages():
        """Poll messages from all loaded plugins.

        Request Body (optional):
            account_id: Filter by account ID
            task_id: Filter by task ID
            levels: Filter by message levels

        Returns:
            Aggregated results from all plugins.
        """
        payload = get_json_payload()
        services = get_services()
        publish_service = services.publish

        result = publish_service.poll_all_plugin_messages(payload)
        return api_success(result)

    @app.post("/api/messages/ack")
    @handle_route_errors(
        default_error_code="message_ack_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def acknowledge_plugin_messages():
        """Acknowledge plugin messages as read/processed.

        Request Body:
            message_ids: List of message IDs to acknowledge
            plugin_id: Plugin ID (optional, inferred from messages if not provided)
            account_id: Account ID (optional)

        Returns:
            Acknowledgement result
        """
        payload = get_json_payload()
        services = get_services()
        publish_service = services.publish

        # Validate required fields
        message_ids = payload.get("message_ids")
        if not message_ids:
            return api_error("message_ids is required", code="missing_message_ids")

        if not isinstance(message_ids, list):
            return api_error("message_ids must be a list", code="invalid_message_ids")

        result = publish_service.ack_plugin_messages(payload)
        return api_success(result)

    @app.post("/api/messages/action-callback")
    @handle_route_errors(
        default_error_code="message_action_callback_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            KeyError: ("message_not_found", 404),
            RuntimeError: ("service_error", 500),
        },
    )
    def invoke_plugin_message_action_callback():
        """Invoke a plugin message action callback."""
        payload = get_json_payload()
        services = get_services()
        publish_service = services.publish
        result = publish_service.invoke_action_callback(payload)
        return api_success(result)

    # ========== Message Action APIs (for frontend interactions) ==========

    @app.post("/api/messages/mark-all-read")
    @handle_route_errors(
        default_error_code="mark_all_read_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def mark_all_messages_read():
        """Mark all messages as read.

        Returns:
            Confirmation message with count of marked messages
        """
        services = get_services()
        publish_service = services.publish

        # Get all pending messages
        result = publish_service.list_plugin_messages()
        messages = result.get("messages", [])

        # Group pending messages by plugin_id
        pending_by_plugin: dict[str, list[str]] = {}
        for m in messages:
            if m.get("status") == "pending":
                plugin_id = m.get("plugin_id", "")
                if plugin_id not in pending_by_plugin:
                    pending_by_plugin[plugin_id] = []
                pending_by_plugin[plugin_id].append(m["message_id"])

        # Acknowledge messages for each plugin separately
        total_marked = 0
        for plugin_id, message_ids in pending_by_plugin.items():
            if message_ids:
                try:
                    publish_service.ack_plugin_messages({
                        "plugin_id": plugin_id,
                        "message_ids": message_ids,
                        "status": "read"
                    })
                    total_marked += len(message_ids)
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).warning(f"Failed to mark messages as read for plugin {plugin_id}: {e}")

        return api_success({
            "message": f"已将 {total_marked} 条消息标记为已读",
            "marked_count": total_marked
        })

    @app.post("/api/messages/clear")
    @handle_route_errors(
        default_error_code="clear_messages_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def clear_all_messages():
        """Clear all messages - permanently delete from database.

        Returns:
            Confirmation message with deleted count
        """
        services = get_services()
        publish_service = services.publish

        # Get message bridge and clear all messages
        result = publish_service.message_bridge.clear_all_messages()
        deleted_count = result.get("deleted_count", 0)

        return api_success({
            "message": f"已清空 {deleted_count} 条消息",
            "deleted_count": deleted_count,
        })

    @app.post("/api/messages/clear-read")
    @handle_route_errors(
        default_error_code="clear_read_messages_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def clear_read_messages():
        """Clear all read messages - delete from database.

        Returns:
            Confirmation message with deleted count
        """
        services = get_services()
        publish_service = services.publish

        # Get message bridge and clear read messages
        result = publish_service.message_bridge.clear_read_messages()
        deleted_count = result.get("deleted_count", 0)

        return api_success({
            "message": f"已删除 {deleted_count} 条已读消息",
            "deleted_count": deleted_count,
        })

    @app.post("/api/messages/settings/refresh-interval")
    @handle_route_errors(
        default_error_code="save_refresh_interval_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def save_refresh_interval():
        """Save auto-refresh interval setting to config file.

        Request Body:
            interval_seconds: Refresh interval in seconds (0 to disable)

        Returns:
            Confirmation message
        """
        from flask import request
        import json

        payload = request.get_json(silent=True) or {}
        interval_seconds = payload.get("interval_seconds", 10)

        # Validate
        if not isinstance(interval_seconds, int) or interval_seconds < 0:
            return api_error("interval_seconds must be a non-negative integer", code="invalid_interval")

        # Load current config
        config_path = None
        try:
            from src.main.config.loader import get_config_path
            config_path = get_config_path("messages.json")
        except Exception:
            pass

        if not config_path:
            # Fallback to default path
            from pathlib import Path
            config_path = Path(__file__).resolve().parents[4] / "res" / "config" / "messages.json"

        # Read existing config
        config = {}
        if config_path.exists():
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    config = json.load(f)
            except Exception:
                config = {}

        # Update refresh settings
        if "refresh" not in config:
            config["refresh"] = {}

        config["refresh"]["interval_seconds"] = interval_seconds
        config["refresh"]["auto_refresh_enabled"] = interval_seconds > 0

        # Save config
        try:
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            return api_error(f"保存配置失败: {str(e)}", code="save_failed", status_code=500)

        interval_label = f"{interval_seconds / 60} 分钟" if interval_seconds >= 60 else f"{interval_seconds} 秒" if interval_seconds > 0 else "已关闭"
        return api_success({
            "message": f"自动刷新间隔已设置为 {interval_label}",
            "interval_seconds": interval_seconds
        })

    @app.post("/api/messages/<message_id>/read")
    @handle_route_errors(
        default_error_code="mark_read_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def mark_message_read(message_id: str):
        """Mark a single message as read.

        Args:
            message_id: The message ID to mark as read

        Returns:
            Confirmation message
        """
        services = get_services()
        publish_service = services.publish

        # Acknowledge the message as read
        publish_service.ack_plugin_messages({
            "message_ids": [message_id],
            "status": "read"
        })

        return api_success({
            "message": f"消息已标记为已读"
        })

    @app.delete("/api/messages/<message_id>")
    @handle_route_errors(
        default_error_code="delete_message_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def delete_single_message(message_id: str):
        """Delete a single message permanently.

        Args:
            message_id: The message ID to delete

        Returns:
            Confirmation message
        """
        services = get_services()
        publish_service = services.publish

        # Delete the message using message bridge
        result = publish_service.message_bridge.delete_messages([message_id])
        deleted_count = result.get("deleted_count", 0)

        if deleted_count == 0:
            return api_error(f"消息 {message_id} 不存在", code="message_not_found", status_code=404)

        return api_success({
            "message": "消息已删除",
            "deleted_count": deleted_count
        })

    @app.post("/api/messages/<message_id>/retry")
    @handle_route_errors(
        default_error_code="retry_message_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def retry_message(message_id: str):
        """Retry a failed message/task.

        Args:
            message_id: The message ID to retry

        Returns:
            Updated message status
        """
        services = get_services()
        publish_service = services.publish

        # Acknowledge the message as retried
        publish_service.ack_plugin_messages({
            "message_ids": [message_id],
            "status": "retrying"
        })

        return api_success({
            "message": f"消息 {message_id} 已重新加入队列",
            "statusBadge": {"label": "处理中", "tone": "cyan"},
            "highlightText": "正在重试",
            "highlightTone": "cyan",
            "timeText": "刚刚"
        })

    @app.post("/api/messages/<message_id>/refresh-qr")
    @handle_route_errors(
        default_error_code="refresh_qr_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def refresh_qr_code(message_id: str):
        """Refresh QR code for auth messages.

        This endpoint now uses the resource store to track and update QR codes.
        The QR code data is stored in the plugin_message_resources table
        and can be refreshed by calling the plugin's refresh_resource callback.

        Args:
            message_id: The message ID to refresh QR for

        Returns:
            Updated QR code data with new image and expiration
        """
        services = get_services()
        publish_service = services.publish

        # Get the message
        result = publish_service.list_plugin_messages()
        messages = result.get("messages", [])
        message = next((m for m in messages if m.get("message_id") == message_id), None)

        if not message:
            return api_error(f"Message {message_id} not found", code="message_not_found", status_code=404)

        plugin_id = message.get("plugin_id", "")
        blocks = message.get("blocks", {})

        # Get the resource store using the same database path as the platform services
        from src.main.publish.message_store import PluginMessageResourceStore
        runtime_db_path = None
        if services.runtime_db:
            # Use the platform's runtime_db path
            runtime_db_path = services.runtime_db.path
        resource_store = PluginMessageResourceStore(runtime_db_path)

        # Step 1: Poll the plugin to get the latest message data (including updated QR)
        # This syncs the platform store with the plugin's shared queue
        try:
            publish_service.poll_plugin_messages({
                "plugin_id": plugin_id,
            })
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to poll plugin for QR refresh: {e}")

        # Step 2: Get the updated message from the platform store
        result = publish_service.list_plugin_messages()
        messages = result.get("messages", [])
        updated_message = next((m for m in messages if m.get("message_id") == message_id), None)

        if updated_message:
            message = updated_message
            blocks = message.get("blocks", {})

        # Step 3: Get QR image from updated message blocks
        qr_image = blocks.get("qr_image_base64", "")
        qr_title = blocks.get("qr_title", "扫码验证")

        # Step 4: Find existing QR resource for this message
        qr_resources = resource_store.get_resources_by_type(message_id, "qr_code")

        if qr_image:
            # We have new QR data from the plugin
            if qr_resources:
                # Update existing resource with new data
                resource = resource_store.update_resource(
                    qr_resources[0].resource_id,
                    resource_data=qr_image,
                    expires_at=_calculate_qr_expiry(),
                    metadata={"title": qr_title},
                )
                if resource is None:
                    # Resource was deleted, create a new one
                    resource = resource_store.create_resource(
                        message_id=message_id,
                        plugin_id=plugin_id,
                        resource_type="qr_code",
                        resource_data=qr_image,
                        mime_type="image/png",
                        expires_at=_calculate_qr_expiry(),
                        metadata={"title": qr_title},
                    )
            else:
                # Create a new resource entry
                resource = resource_store.create_resource(
                    message_id=message_id,
                    plugin_id=plugin_id,
                    resource_type="qr_code",
                    resource_data=qr_image,
                    mime_type="image/png",
                    expires_at=_calculate_qr_expiry(),
                    metadata={"title": qr_title},
                )
        else:
            # No QR data in message, try to invoke plugin callback to generate one
            if qr_resources:
                # Already has a resource, return it
                resource = qr_resources[0]
            else:
                # Try plugin callback as fallback
                try:
                    callback_result = publish_service.invoke_action_callback({
                        "message_id": message_id,
                        "callback_name": "refresh_qr",
                        "callback_payload": {}
                    })
                    if callback_result.get("ok"):
                        qr_data = callback_result.get("qr_data", {})
                        qr_image = qr_data.get("image_base64", "") if qr_data else ""
                        if qr_image:
                            resource = resource_store.create_resource(
                                message_id=message_id,
                                plugin_id=plugin_id,
                                resource_type="qr_code",
                                resource_data=qr_image,
                                mime_type="image/png",
                                expires_at=_calculate_qr_expiry(),
                            )
                        else:
                            return api_success({
                                "message": "插件未返回新的二维码",
                                "resource_id": None,
                            })
                    else:
                        return api_success({
                            "message": "无法刷新二维码，插件未提供刷新功能",
                            "resource_id": None,
                        })
                except Exception as e:
                    return api_success({
                        "message": f"刷新二维码失败: {str(e)}",
                        "resource_id": None,
                    })

        refreshed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return api_success({
            "message": "二维码已刷新",
            "resource_id": resource.resource_id,
            "image_base64": resource.resource_data,
            "expires_at": resource.expires_at,
            "refreshed_at": refreshed_at,
            "expire_text": _format_expire_text(resource.expires_at),
        })

    @app.post("/api/messages/<message_id>/dismiss")
    @handle_route_errors(
        default_error_code="dismiss_message_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def dismiss_message(message_id: str):
        """Dismiss a message.

        Args:
            message_id: The message ID to dismiss

        Returns:
            Confirmation message
        """
        services = get_services()
        publish_service = services.publish

        # Acknowledge the message as dismissed
        publish_service.ack_plugin_messages({
            "message_ids": [message_id],
            "status": "dismissed"
        })

        return api_success({
            "message": f"消息 {message_id} 已忽略"
        })

    # ========== Test Message Generator API ==========

    @app.post("/api/test-messages/generate")
    @handle_route_errors(
        default_error_code="generate_test_messages_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def generate_test_messages():
        """Generate test messages for testing the message notification system.

        This endpoint calls the test message generator plugin to create
        sample messages with various levels and categories.

        Request Body (optional):
            count: Number of messages to generate (default: 5, max: 20)
            levels: List of levels to include ["info", "warning", "error", "success"]
            categories: List of categories to include ["log", "auth", "publish"]
            with_action: Whether to include action callbacks (default: true)

        Returns:
            Generation result with message IDs and count
        """
        payload = get_json_payload()
        services = get_services()

        # Get the test message generator plugin
        try:
            plugin = services.plugin_manager.get_plugin("plugin-test-message-generator")
        except Exception:
            return api_error(
                "Test message generator plugin not found. Make sure plugin-test-message-generator is installed.",
                code="plugin_not_found",
                status_code=404,
            )

        # Validate and constrain parameters
        count = min(int(payload.get("count", 5)), 20)
        levels = payload.get("levels") or ["info", "warning", "error", "success"]
        categories = payload.get("categories") or ["log", "auth", "publish"]
        with_action = payload.get("with_action", True)

        # Generate messages
        result = plugin.generate_messages({
            "count": count,
            "levels": levels,
            "categories": categories,
            "with_action": with_action,
        })

        return api_success({
            "message": f"成功生成 {result['generated_count']} 条测试消息",
            "generated_count": result["generated_count"],
            "message_ids": result["message_ids"],
            "total_messages": result["total_messages"],
        })

    @app.post("/api/test-messages/custom")
    @handle_route_errors(
        default_error_code="create_custom_message_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def create_custom_test_message():
        """Create a custom test message with specific content blocks.

        Request Body:
            title: Message title (required)
            message: Message summary text (required)
            level: Message level - info/warning/error/success (default: info)
            category: Message category - log/auth/publish/quota (default: log)
            qr_image_base64: Base64 encoded QR code image (optional)
            qr_title: QR section title (default: "扫码验证")
            flow_steps: List of custom flow steps (optional)
                - title: Step title
                - description: Step description
                - state: completed/active/waiting/failed
                - time_text: Time text (optional)
                - badge_label: Badge label (optional)
                - hint_text: Hint text (optional)
                - hint_tone: Hint tone (optional)
            error_title: Error section title (optional)
            error_subtitle: Error section subtitle (optional)
            error_lines: List of error detail lines (optional)

        Returns:
            Created message ID and total count
        """
        payload = get_json_payload()
        services = get_services()

        # Validate required fields
        if not payload.get("title"):
            return api_error("title is required", code="missing_title")
        if not payload.get("message"):
            return api_error("message is required", code="missing_message")

        # Get the test message generator plugin
        try:
            plugin = services.plugin_manager.get_plugin("plugin-test-message-generator")
        except Exception:
            return api_error(
                "Test message generator plugin not found. Make sure plugin-test-message-generator is installed.",
                code="plugin_not_found",
                status_code=404,
            )

        # Create custom message
        result = plugin.create_custom_message(payload)

        return api_success({
            "message": "成功创建自定义测试消息",
            "message_id": result["message_id"],
            "total_messages": result["total_messages"],
        })

    @app.post("/api/test-messages/clear")
    @handle_route_errors(
        default_error_code="clear_test_messages_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def clear_test_messages():
        """Clear all test messages from the test message generator plugin.

        Returns:
            Clear result with count of cleared messages
        """
        services = get_services()

        # Get the test message generator plugin
        try:
            plugin = services.plugin_manager.get_plugin("plugin-test-message-generator")
        except Exception:
            return api_error(
                "Test message generator plugin not found.",
                code="plugin_not_found",
                status_code=404,
            )

        # Clear messages
        result = plugin.clear_messages()

        return api_success({
            "message": f"已清空 {result['cleared_count']} 条测试消息",
            "cleared_count": result["cleared_count"],
        })
