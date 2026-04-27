"""
Task Queue API Implementation

Provides page data for the task queue page.
Frozen at P4-L3 contract.

Also provides real publish task API endpoints.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, request

from src.main.web.routes.utils import (
    api_error,
    api_success,
    get_json_payload,
    get_services,
    handle_route_errors,
)

# ============================================================
# 平台扩展设置配置
# ============================================================

def _get_platform_extensions_config() -> dict:
    """获取平台扩展设置配置"""
    return {
        "contentPrefix": {
            "enabled": True,
            "type": "textarea",
            "label": "内容前缀",
            "description": "此内容会原样插入到发布内容之前",
            "placeholder": "例如：> 本文首发于我的博客\n\n"
        },
        "contentSuffix": {
            "enabled": True,
            "type": "textarea",
            "label": "内容后缀",
            "description": "此内容会原样插入到发布内容之后",
            "placeholder": "例如：\n\n---\n> 关注我获取更多内容"
        }
    }


def _get_standard_fields_config() -> dict:
    """获取标准字段配置"""
    return {
        "title": {
            "key": "title",
            "label": "标题",
            "type": "text",
            "required": True,
            "placeholder": "请输入文章标题"
        },
        "cover": {
            "key": "cover",
            "label": "封面图片",
            "type": "image",
            "description": "建议尺寸 900x500"
        },
        "digest": {
            "key": "digest",
            "label": "摘要",
            "type": "textarea",
            "rows": 3,
            "placeholder": "请输入文章摘要（可选）"
        },
        "category": {
            "key": "category",
            "label": "分类",
            "type": "select",
            "dynamic": True,
            "placeholder": "选择分类"
        },
        "tags": {
            "key": "tags",
            "label": "标签",
            "type": "tag-input",
            "maxTags": 5,
            "placeholder": "输入标签后按回车"
        },
        "comments": {
            "key": "comments",
            "label": "开启评论",
            "type": "toggle",
            "default": True
        },
        "visibility": {
            "key": "visibility",
            "label": "可见性",
            "type": "radio",
            "options": [
                {"value": "public", "label": "公开"},
                {"value": "private", "label": "私密"},
                {"value": "fans_only", "label": "仅粉丝可见"}
            ],
            "default": "public"
        },
        "original_url": {
            "key": "original_url",
            "label": "原文链接",
            "type": "text",
            "placeholder": "如有原文，请填写链接"
        }
    }

# Status configuration
STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
STATUS_WAITING_CHALLENGE = "waiting_challenge"
STATUS_SUCCESS = "success"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"

# Task status to display mapping
_STATUS_LABEL_MAP = {
    STATUS_PENDING: ("待处理", "yellow"),
    STATUS_RUNNING: ("执行中", "cyan"),
    STATUS_COMPLETED: ("已完成", "green"),
    STATUS_FAILED: ("失败", "red"),
    STATUS_CANCELLED: ("已取消", "gray"),
}
_STATUS_LABEL_MAP[STATUS_WAITING_CHALLENGE] = ("等待验证", "yellow")
_STATUS_LABEL_MAP[STATUS_SUCCESS] = ("已完成", "green")


def _get_status_label(status: str) -> tuple[str, str]:
    """Get status label and tone for a given status.

    Returns:
        Tuple of (label, tone)
    """
    return _STATUS_LABEL_MAP.get(status, (status, "gray"))


def _calculate_elapsed_time(created_at: str | None, updated_at: str | None) -> str:
    """Calculate elapsed time string from timestamps.

    Args:
        created_at: Task creation timestamp
        updated_at: Task update timestamp

    Returns:
        Elapsed time string in HH:MM:SS format
    """
    try:
        if updated_at:
            updated = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
        elif created_at:
            updated = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        else:
            return "00:00:00"

        now = datetime.now(updated.tzinfo)
        delta = now - updated

        hours, remainder = divmod(int(delta.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    except Exception:
        return "00:00:00"


def _format_relative_time(timestamp: str | None) -> str:
    """Format timestamp as relative time string.

    Args:
        timestamp: ISO format timestamp

    Returns:
        Relative time string (e.g., "刚刚", "5分钟前")
    """
    try:
        if not timestamp:
            return "未知"

        dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        now = datetime.now(dt.tzinfo)
        delta = now - dt

        seconds = int(delta.total_seconds())

        if seconds < 60:
            return "刚刚"
        elif seconds < 3600:
            minutes = seconds // 60
            return f"{minutes}分钟前"
        elif seconds < 86400:
            hours = seconds // 3600
            return f"{hours}小时前"
        elif seconds < 604800:
            days = seconds // 86400
            return f"{days}天前"
        else:
            return dt.strftime("%Y-%m-%d")
    except Exception:
        return "未知"


def _get_platform_accent(plugin_id: str) -> str:
    """Get accent color for a platform/plugin.

    Args:
        plugin_id: Plugin identifier

    Returns:
        Accent color name
    """
    # Map known plugins to accent colors
    accent_map = {
        "mp.weixin.qq.com": "green",
        "wechat": "green",
        "zhihu": "blue",
        "csdn": "red",
        "juejin": "purple",
        "bilibili": "pink",
        "github": "gray",
    }
    normalized = str(plugin_id or "").strip().lower()
    normalized = normalized.removeprefix("plugin-")
    return accent_map.get(normalized, "blue")


def _transform_task_to_contract(task: dict[str, Any], services) -> dict[str, Any]:
    """Transform a single task to contract format.

    Args:
        task: Raw task data from repository
        services: Platform services container

    Returns:
        Transformed task in contract format
    """
    task_id = task.get("task_id", "")
    status = task.get("status", STATUS_PENDING)
    plugin_id = task.get("plugin_id", "")
    account_id = task.get("account_id", "")
    article_id = task.get("article_id", "")
    created_at = task.get("created_at", "")
    updated_at = task.get("updated_at", "")

    # Get status info
    status_label, status_tone = _get_status_label(status)

    # Get plugin info
    plugin_name = plugin_id
    try:
        plugin_record = services.plugin_manager.get_plugin_record(plugin_id)
        if plugin_record:
            plugin_name = plugin_record.manifest.get("name", plugin_id)
    except Exception:
        pass

    # Get account info
    account_name = account_id
    try:
        account = services.accounts.get_account(plugin_id, account_id)
        account_name = account.get("display_name", account_id)
    except Exception:
        pass

    # Get article info
    article_title = article_id
    try:
        article = services.articles.repository.get(article_id)
        if article:
            metadata = article.metadata or {}
            article_title = metadata.get("title", article_id)
    except Exception:
        pass

    # Build task title
    task_title = f"发布「{article_title}」到{plugin_name}"

    # Calculate elapsed time
    elapsed = _calculate_elapsed_time(created_at, updated_at)

    # Determine task type
    task_type = {"value": "publish", "label": "发布任务"}

    # Build platform info
    platform_accent = _get_platform_accent(plugin_id)

    # Determine priority
    priority = "normal"
    priority_label = "普通优先级"

    # Build task dict
    return {
        "id": task_id,
        "title": task_title,
        "taskType": task_type,
        "platform": {
            "id": plugin_id,
            "name": plugin_name,
            "accent": platform_accent,
        },
        "priority": priority,
        "priorityLabel": priority_label,
        "status": status,
        "statusLabel": status_label,
        "statusTone": status_tone,
        "progress": _get_task_progress(task, status),
        "elapsed": elapsed,
        "currentStep": _get_task_step(task, status),
        "statusAccent": status_tone,
        # Additional fields for API compatibility
        "taskId": task_id,
        "pluginId": plugin_id,
        "pluginName": plugin_name,
        "accountId": account_id,
        "accountName": account_name,
        "articleId": article_id,
        "articleTitle": article_title,
        "createdAt": created_at,
        "updatedAt": updated_at,
    }


def _get_task_progress(task: dict[str, Any], status: str) -> int:
    """Get task progress percentage based on status.

    Args:
        task: Task data
        status: Task status

    Returns:
        Progress percentage (0-100)
    """
    # Check for explicit progress in metadata
    metadata = task.get("metadata", {}) or {}
    if "progress" in metadata:
        return int(metadata["progress"])

    # Calculate from status
    if status == STATUS_COMPLETED:
        return 100
    elif status == STATUS_RUNNING:
        return 50  # Default mid-progress
    elif status == STATUS_FAILED:
        return 0
    elif status == STATUS_CANCELLED:
        return 0
    else:  # pending
        return 0


def _get_task_step(task: dict[str, Any], status: str) -> str:
    """Get current task step description.

    Args:
        task: Task data
        status: Task status

    Returns:
        Step description string
    """
    # Check for explicit step in metadata
    metadata = task.get("metadata", {}) or {}
    if "step" in metadata:
        return str(metadata["step"])

    # Generate from status
    step_map = {
        STATUS_PENDING: "等待执行...",
        STATUS_RUNNING: "正在处理发布任务...",
        STATUS_COMPLETED: "发布完成",
        STATUS_FAILED: "发布失败",
        STATUS_CANCELLED: "已取消",
    }
    return step_map.get(status, "未知状态")


def _transform_tasks_to_contract(tasks: list[dict[str, Any]], services) -> dict[str, Any]:
    """Transform tasks list to contract format.

    Args:
        tasks: List of raw task data from repository
        services: Platform services container

    Returns:
        Contract format dict with page metadata and tasks
    """
    # Separate tasks by status
    running_tasks: list[dict[str, Any]] = []
    pending_tasks: list[dict[str, Any]] = []
    completed_tasks: list[dict[str, Any]] = []
    failed_tasks: list[dict[str, Any]] = []

    for task in tasks:
        status = task.get("status", STATUS_PENDING)
        transformed = _transform_task_to_contract(task, services)

        if status == STATUS_RUNNING:
            running_tasks.append(transformed)
        elif status == STATUS_PENDING:
            pending_tasks.append(transformed)
        elif status == STATUS_COMPLETED:
            completed_tasks.append(transformed)
        elif status == STATUS_FAILED:
            failed_tasks.append(transformed)

    # Calculate summary counts
    total_count = len(tasks)
    pending_count = len(pending_tasks)
    running_count = len(running_tasks)
    completed_count = len(completed_tasks)
    failed_count = len(failed_tasks)

    # Build recent completed list (last 5)
    recent_completed = []
    for task in completed_tasks[:5]:
        recent_completed.append({
            "id": task["id"],
            "title": task["title"],
            "result": "success",
            "resultText": "发布成功",
            "platform": task["platform"],
            "timeText": _calculate_elapsed_time(task.get("createdAt"), task.get("updatedAt")),
            "relativeTime": _format_relative_time(task.get("updatedAt")),
        })

    # Add failed tasks to recent completed
    for task in failed_tasks[:3]:
        recent_completed.append({
            "id": task["id"],
            "title": task["title"],
            "result": "failed",
            "resultText": "发布失败",
            "platform": task["platform"],
            "timeText": _calculate_elapsed_time(task.get("createdAt"), task.get("updatedAt")),
            "relativeTime": _format_relative_time(task.get("updatedAt")),
        })

    # Build platform loads (simplified - just count by plugin)
    platform_loads = []
    plugin_counts: dict[str, int] = {}

    for task in running_tasks:
        plugin_id = task.get("pluginId", task.get("platform", {}).get("id", ""))
        plugin_counts[plugin_id] = plugin_counts.get(plugin_id, 0) + 1

    for plugin_id, count in plugin_counts.items():
        plugin_name = plugin_id
        try:
            plugin_record = services.plugin_manager.get_plugin_record(plugin_id)
            if plugin_record:
                plugin_name = plugin_record.manifest.get("name", plugin_id)
        except Exception:
            pass

        platform_loads.append({
            "name": plugin_name,
            "accent": _get_platform_accent(plugin_id),
            "usagePercent": min(count * 25, 100),  # Simplified calculation
            "statusText": f"{min(count * 25, 100)}%",
        })

    return {
        "page": {
            "title": "任务队列",
            "subtitle": "管理发布任务和执行记录",
            "documentTitle": "Obsidian Publisher - 任务队列",
            "loadingText": "正在加载任务队列数据...",
            "emptyText": "当前筛选条件下没有任务",
        },
        "queueOverview": {
            "status": {
                "isPaused": False,
                "text": "队列运行中",
                "accent": "cyan",
                "parallelLabel": "并发",
                "activeWorkers": running_count,
                "maxWorkers": 4,
            },
            "summaryCards": [
                {
                    "id": "running",
                    "label": "运行中",
                    "value": str(running_count),
                    "badge": "实时",
                    "icon": "clock",
                    "accent": "cyan",
                    "pulse": running_count > 0,
                    "helperText": "正在执行的任务",
                },
                {
                    "id": "pending",
                    "label": "等待中",
                    "value": str(pending_count),
                    "badge": "正常",
                    "icon": "queue",
                    "accent": "yellow",
                    "pulse": False,
                    "helperText": "排队等待的任务",
                },
                {
                    "id": "completed",
                    "label": "已完成",
                    "value": str(completed_count),
                    "badge": "历史",
                    "icon": "success",
                    "accent": "green",
                    "pulse": False,
                    "helperText": "成功完成的任务",
                },
                {
                    "id": "failed",
                    "label": "失败",
                    "value": str(failed_count),
                    "badge": "警告",
                    "icon": "warning",
                    "accent": "red",
                    "pulse": failed_count > 0,
                    "helperText": "执行失败的任务",
                },
            ],
        },
        "tasks": {
            "running": running_tasks,
            "pending": pending_tasks,
        },
        "platformLoads": platform_loads,
        "recentCompleted": recent_completed,
        "filters": {
            "defaultValue": "all",
            "items": [
                {"value": "all", "label": "全部任务"},
                {"value": "publish", "label": "发布任务"},
                {"value": "sync", "label": "同步任务"},
            ],
        },
        "summary": {
            "totalCount": total_count,
            "pendingCount": pending_count,
            "runningCount": running_count,
            "completedCount": completed_count,
            "failedCount": failed_count,
        },
        "meta": {
            "frozenAt": "P4-L3",
            "schemaVersion": "1.0.0",
        },
    }


_STATUS_LABEL_MAP[STATUS_WAITING_CHALLENGE] = ("等待验证", "yellow")
_STATUS_LABEL_MAP[STATUS_SUCCESS] = ("已完成", "green")


def _build_task_detail(task: dict[str, Any]) -> dict[str, Any]:
    metadata = task.get("metadata", {}) or {}
    logs = []
    for item in task.get("history", []) or []:
        details = item.get("details", {}) or {}
        logs.append(
            {
                "time": item.get("created_at") or item.get("at") or "",
                "message": item.get("message") or details.get("message") or item.get("event") or "task_updated",
                "highlight": item.get("level") in {"warning", "error"},
            }
        )
    dispatches = []
    for target in metadata.get("targets", []) or []:
        target_status = target.get("status", STATUS_PENDING)
        _, tone = _get_status_label(target_status)
        dispatches.append(
            {
                "platform": target.get("platform_id") or target.get("plugin_id") or "-",
                "statusText": _get_status_label(target_status)[0],
                "accent": tone,
                "pulse": target_status in {STATUS_RUNNING, STATUS_WAITING_CHALLENGE},
                "dimmed": target_status in {STATUS_FAILED, STATUS_CANCELLED},
            }
        )
    actions = []
    if task.get("status") == STATUS_WAITING_CHALLENGE:
        challenge = task.get("challenge") or {}
        challenge_actions = challenge.get("actions") if isinstance(challenge, dict) else []
        if isinstance(challenge_actions, list):
            for action in challenge_actions:
                if not isinstance(action, dict):
                    continue
                actions.append({
                    "label": action.get("label") or action.get("title") or "Continue",
                    "variant": "primary" if action.get("primary") else "secondary",
                    "callbackName": action.get("callback_name") or action.get("callbackName") or "",
                    "callbackPayload": action.get("callback_payload") or action.get("callbackPayload") or {},
                    "taskAction": "continue_challenge",
                })
        if not actions:
            actions.append({
                "label": "继续处理",
                "variant": "primary",
                "callbackName": "resume_browser_draft_publish",
                "callbackPayload": {},
                "taskAction": "continue_challenge",
            })
    return {"icon": "document", "logs": logs, "dispatches": dispatches, "actions": actions}


def _get_task_progress(task: dict[str, Any], status: str) -> int:
    metadata = task.get("metadata", {}) or {}
    if "progress" in metadata:
        return int(metadata["progress"])
    if "progress_percent" in task:
        return int(task.get("progress_percent") or 0)
    if status in {STATUS_SUCCESS, STATUS_COMPLETED}:
        return 100
    if status == STATUS_WAITING_CHALLENGE:
        return 75
    if status == STATUS_RUNNING:
        return 50
    return 0


def _get_task_step(task: dict[str, Any], status: str) -> str:
    metadata = task.get("metadata", {}) or {}
    if task.get("current_step_text"):
        return str(task.get("current_step_text"))
    if "step" in metadata:
        return str(metadata["step"])
    step_map = {
        STATUS_PENDING: "等待执行",
        STATUS_RUNNING: "正在处理发布任务",
        STATUS_WAITING_CHALLENGE: "等待验证完成",
        STATUS_SUCCESS: "发布完成",
        STATUS_COMPLETED: "发布完成",
        STATUS_FAILED: "发布失败",
        STATUS_CANCELLED: "已取消",
    }
    return step_map.get(status, "未知状态")


def _transform_task_to_contract(task: dict[str, Any], services) -> dict[str, Any]:
    task_id = task.get("task_id", "")
    status = task.get("status", STATUS_PENDING)
    metadata = task.get("metadata", {}) or {}
    plugin_id = task.get("plugin_id") or metadata.get("plugin_id") or ""
    account_id = task.get("account_id") or metadata.get("account_id") or ""
    article_id = task.get("article_id", "")
    created_at = task.get("created_at", "")
    updated_at = task.get("updated_at", "")
    status_label, status_tone = _get_status_label(status)
    plugin_name = plugin_id
    try:
        plugin_record = services.plugin_manager.get_plugin_record(plugin_id)
        if plugin_record:
            plugin_name = plugin_record.manifest.get("name", plugin_id)
    except Exception:
        pass
    account_name = account_id
    try:
        account = services.accounts.get_account(plugin_id, account_id)
        if isinstance(account, dict):
            account_name = account.get("display_name", account_id)
    except Exception:
        pass
    article_title = article_id
    try:
        getter = getattr(services.articles.repository, "get_by_article_id", None)
        article = getter(article_id) if callable(getter) else None
        if article is not None:
            article_title = getattr(article, "title", None) or article_id
    except Exception:
        pass
    if article_title == article_id:
        try:
            row = services.runtime_db.fetch_one("SELECT title FROM articles WHERE article_id = ?", (article_id,))
            if row:
                article_title = row.get("title") or article_id
        except Exception:
            pass
    priority = task.get("priority_code") or metadata.get("priority_code") or "normal"
    priority_labels = {"high": "高优先级", "normal": "普通优先级", "low": "低优先级"}
    task_type_value = task.get("task_type") or metadata.get("task_type") or "publish"
    return {
        "id": task_id,
        "title": f"发布《{article_title}》到{plugin_name}",
        "taskType": {"value": task_type_value, "label": "发布任务" if task_type_value == "publish" else str(task_type_value)},
        "platform": {"id": plugin_id, "name": plugin_name, "accent": _get_platform_accent(plugin_id)},
        "priority": priority,
        "priorityLabel": priority_labels.get(priority, priority),
        "status": status,
        "statusText": status_label,
        "statusLabel": status_label,
        "statusTone": status_tone,
        "progress": _get_task_progress(task, status),
        "elapsed": _calculate_elapsed_time(created_at, updated_at),
        "currentStep": _get_task_step(task, status),
        "statusAccent": status_tone,
        "queuePosition": task.get("queue_position") or metadata.get("queue_position"),
        "taskId": task_id,
        "pluginId": plugin_id,
        "pluginName": plugin_name,
        "accountId": account_id,
        "accountName": account_name,
        "articleId": article_id,
        "articleTitle": article_title,
        "createdAt": created_at,
        "updatedAt": updated_at,
        "detail": _build_task_detail(task),
    }


def _get_plugin_field_mapping(services, plugin_id: str) -> dict[str, str]:
    """Read plugin publish field mapping from manifest if available."""
    try:
        details = services.plugin_manager.get_plugin_details(plugin_id)
    except Exception:
        return {}

    manifest = details.get("manifest", {}) if isinstance(details, dict) else {}
    raw_manifest = manifest.get("raw", manifest) if isinstance(manifest, dict) else {}
    publish_config = raw_manifest.get("publishConfig", {}) if isinstance(raw_manifest, dict) else {}
    field_mapping = publish_config.get("fieldMapping", {}) if isinstance(publish_config, dict) else {}
    if not isinstance(field_mapping, dict):
        return {}
    return {
        str(source).strip(): str(target).strip()
        for source, target in field_mapping.items()
        if str(source).strip() and str(target).strip()
    }


def _normalize_publish_config_for_plugin(services, plugin_id: str, config: dict[str, Any]) -> dict[str, Any]:
    """Map generic form fields to plugin-specific payload fields."""
    normalized = dict(config or {})
    field_mapping = _get_plugin_field_mapping(services, plugin_id)

    for source_key, target_key in field_mapping.items():
        if source_key not in normalized:
            continue
        if target_key in normalized and normalized.get(target_key) not in (None, "", []):
            continue
        normalized[target_key] = normalized.get(source_key)

    # Common aliases used by current account-management storage.
    if not normalized.get("thumb_image") and normalized.get("cover"):
        normalized["thumb_image"] = normalized.get("cover")

    return normalized


def _build_account_runtime_payload(services, plugin_id: str, account_id: str, publish_config: dict[str, Any]) -> dict[str, Any]:
    """Flatten account config + credentials into plugin runtime payload."""
    account = services.accounts.get_account(plugin_id, account_id)
    if not isinstance(account, dict):
        account = {}
    runtime_payload = services.config.get_merged_runtime_config(
        plugin_id,
        account_context=account,
    )

    credentials = account.get("credentials", {})
    account_config = account.get("config", {})
    session_summary = account.get("session_summary", {})
    if not isinstance(credentials, dict):
        credentials = {}
    if not isinstance(account_config, dict):
        account_config = {}
    if not isinstance(session_summary, dict):
        session_summary = {}

    runtime_payload["account_id"] = account_id
    runtime_payload["display_name"] = account.get("display_name", "")

    account_style_id = str(
        account_config.get("marktrans_style_id")
        or account_config.get("template_id")
        or ""
    ).strip()
    runtime_style_id = str(runtime_payload.get("marktrans_style_id") or "").strip()
    if account_style_id and runtime_style_id in {"", "0", "0.0"}:
        runtime_payload["marktrans_style_id"] = account_style_id

    # WeChat plugin expects appid/appsecret, while the account module stores api_key/api_secret.
    if not runtime_payload.get("appid"):
        runtime_payload["appid"] = (
            str(credentials.get("appid") or "").strip()
            or str(credentials.get("api_key") or "").strip()
        )
    if not runtime_payload.get("appsecret"):
        runtime_payload["appsecret"] = (
            str(credentials.get("appsecret") or "").strip()
            or str(credentials.get("api_secret") or "").strip()
        )
    if not runtime_payload.get("cookie"):
        runtime_payload["cookie"] = (
            str(credentials.get("cookie") or "").strip()
            or str(session_summary.get("cookie") or "").strip()
        )
    if not runtime_payload.get("username"):
        runtime_payload["username"] = (
            str(credentials.get("username") or "").strip()
            or str(credentials.get("account") or "").strip()
        )
    if not runtime_payload.get("password"):
        runtime_payload["password"] = str(credentials.get("password") or "").strip()
    if not runtime_payload.get("browser_profile_path"):
        runtime_payload["browser_profile_path"] = (
            str(account_config.get("browser_profile_path") or "").strip()
            or str(session_summary.get("browser_profile_path") or "").strip()
        )
    if not runtime_payload.get("publish_strategy"):
        runtime_payload["publish_strategy"] = (
            str(publish_config.get("publish_strategy") or "").strip()
            or str(account_config.get("publish_strategy") or "").strip()
            or "openapi_then_browser"
        )

    if not runtime_payload.get("author"):
        runtime_payload["author"] = (
            str(publish_config.get("author") or "").strip()
            or str(account_config.get("author_name") or "").strip()
        )
    if not runtime_payload.get("thumb_image"):
        runtime_payload["thumb_image"] = (
            str(publish_config.get("thumb_image") or "").strip()
            or str(account_config.get("thumb_image") or "").strip()
        )
    if not runtime_payload.get("attachment_directory_path"):
        attachment_directory_path = (
            str(publish_config.get("attachment_directory_path") or "").strip()
            or str(account_config.get("attachment_directory_path") or "").strip()
        )
        if not attachment_directory_path:
            try:
                repo_config = services.config.get_resource_repository_config()
                attachment_directory_path = str(
                    (repo_config.get("repository", {}) if isinstance(repo_config, dict) else {}).get("asset_directory") or ""
                ).strip()
            except Exception:
                attachment_directory_path = ""
        runtime_payload["attachment_directory_path"] = attachment_directory_path

    return runtime_payload


def _resolve_draft_method(plugin: Any) -> str:
    if callable(getattr(plugin, "publish_draft", None)):
        return "publish_draft"
    if callable(getattr(plugin, "create_draft", None)):
        return "create_draft"
    if callable(getattr(plugin, "publish", None)):
        return "publish"
    raise AttributeError("plugin does not expose a draft publish method")


def _normalize_draft_result(result: dict[str, Any]) -> dict[str, Any]:
    draft_id = (
        str(result.get("draft_id") or "").strip()
        or str(result.get("draft_media_id") or "").strip()
    )
    normalized = dict(result)
    if draft_id:
        normalized["draft_id"] = draft_id
    return normalized


def _merge_publish_payload(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    """Merge publish payloads without letting empty form values erase runtime defaults."""
    merged = dict(base or {})
    for key, value in (overlay or {}).items():
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            continue
        if key in {"marktrans_style_id", "template_id"}:
            overlay_style = str(value).strip()
            base_style = str(merged.get(key) or merged.get("marktrans_style_id") or "").strip()
            if overlay_style in {"0", "0.0"} and base_style not in {"", "0", "0.0"}:
                continue
        merged[key] = value
    return merged


def _coerce_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item or "").strip()]
    return [str(value).strip()] if str(value or "").strip() else []


def _resolve_publish_account_ids(services, plugin_id: str, raw_value: Any) -> list[str]:
    account_ids = _coerce_string_list(raw_value)
    if account_ids:
        return account_ids

    try:
        accounts = services.accounts.list_accounts_by_plugin(plugin_id)
    except Exception:
        return []

    if not accounts:
        return []

    for account in accounts:
        if account.get("active") or account.get("is_default"):
            account_id = str(account.get("account_id") or "").strip()
            if account_id:
                return [account_id]

    first_account_id = str(accounts[0].get("account_id") or "").strip()
    return [first_account_id] if first_account_id else []


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _resolve_publish_vault_root(services, resolved_file_path: Path) -> Path:
    repo_context = getattr(services, "repo_context", None)
    repo_root = str(getattr(repo_context, "repo_root", "") or "").strip()
    if repo_root:
        root_path = Path(repo_root).resolve(strict=False)
        if _is_relative_to(resolved_file_path, root_path):
            return root_path
    return resolved_file_path.parent.resolve(strict=False)


def _resolve_publish_article_reference(services, file_path: str) -> dict[str, Any]:
    """Scan the selected Markdown file and return the DB-backed article reference."""

    resolved_file_path = Path(file_path).expanduser().resolve(strict=False)
    if not resolved_file_path.exists():
        raise ValueError(f"发布文件不存在: {file_path}")
    if not resolved_file_path.is_file():
        raise ValueError(f"发布路径不是文件: {file_path}")
    if resolved_file_path.suffix.lower() != ".md":
        raise ValueError("当前发布链路只支持 Markdown 文件")

    vault_root = _resolve_publish_vault_root(services, resolved_file_path)
    article_record = services.articles.scan_file(resolved_file_path, vault_root=vault_root)
    storage_article_id = services.articles.get_storage_article_id_by_path(article_record.current_path)
    article_id = (
        str(storage_article_id or "").strip()
        or str(article_record.article_id or "").strip()
        or article_record.current_path
    )
    return {
        "article_id": article_id,
        "article_record": article_record,
        "file_path": str(resolved_file_path),
        "vault_root": str(vault_root),
        "current_path": article_record.current_path,
        "title": article_record.title,
        "content_md5": article_record.content_md5,
        "status": article_record.status,
    }


def _publish_result_status(task_result: dict[str, Any]) -> str:
    task = task_result.get("task", {}) if isinstance(task_result, dict) else {}
    status = str(task.get("status") or "").strip().lower()
    if status:
        return status

    plugin_response = task_result.get("plugin_response", {}) if isinstance(task_result, dict) else {}
    if isinstance(plugin_response, dict):
        plugin_task = plugin_response.get("task", {})
        if isinstance(plugin_task, dict):
            status = str(plugin_task.get("status") or "").strip().lower()
            if status:
                return status
        result_payload = plugin_response.get("result", {})
        if isinstance(result_payload, dict):
            status = str(result_payload.get("status") or "").strip().lower()
            if status:
                return status

    return STATUS_SUCCESS if bool(task_result.get("ok")) else STATUS_FAILED


def _build_publish_task_command(
    services,
    *,
    plugin_id: str,
    account_id: str = "",
    article_id: str = "",
    article_path: str = "",
    publish_mode: str = "draft",
    config: dict[str, Any] | None = None,
    payload: dict[str, Any] | None = None,
    account_context: dict[str, Any] | None = None,
    login_payload: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized_config = _normalize_publish_config_for_plugin(
        services,
        plugin_id,
        dict(config or {}),
    )

    runtime_payload: dict[str, Any] = {}
    if account_id:
        try:
            runtime_payload = _build_account_runtime_payload(
                services,
                plugin_id,
                account_id,
                normalized_config,
            )
        except Exception:
            if account_context:
                runtime_payload = dict(account_context)
            else:
                raise

    execution_payload = _merge_publish_payload(runtime_payload, normalized_config)
    execution_payload = _merge_publish_payload(execution_payload, dict(payload or {}))
    if article_path:
        execution_payload["article_path"] = str(Path(article_path).resolve())
    if article_id and "article_id" not in execution_payload:
        execution_payload["article_id"] = article_id
    execution_payload["plugin_id"] = plugin_id
    if account_id:
        execution_payload["account_id"] = account_id
    execution_payload["publish_mode"] = publish_mode

    merged_metadata = dict(metadata or {})
    merged_metadata.setdefault("trigger_source", "publish_execute")
    merged_metadata.setdefault("task_type", "publish")
    merged_metadata.setdefault("platform_id", plugin_id)
    if article_path:
        merged_metadata.setdefault("source_file_path", str(Path(article_path).resolve()))

    account_context = _merge_publish_payload(runtime_payload, dict(account_context or {}))
    if account_id and not account_context.get("account_id"):
        account_context["account_id"] = account_id
    login_payload = _merge_publish_payload(account_context, dict(login_payload or {}))

    return {
        "plugin_id": plugin_id,
        "platform_id": plugin_id,
        "account_id": account_id,
        "article_id": article_id or execution_payload.get("article_id") or article_path,
        "publish_mode": publish_mode,
        "payload": execution_payload,
        "account_context": account_context,
        "login_payload": login_payload,
        "metadata": merged_metadata,
    }


def _transform_tasks_to_contract(tasks: list[dict[str, Any]], services) -> dict[str, Any]:
    running_tasks: list[dict[str, Any]] = []
    pending_tasks: list[dict[str, Any]] = []
    completed_tasks: list[dict[str, Any]] = []
    failed_tasks: list[dict[str, Any]] = []
    for task in tasks:
        status = task.get("status", STATUS_PENDING)
        transformed = _transform_task_to_contract(task, services)
        if status in {STATUS_RUNNING, STATUS_WAITING_CHALLENGE}:
            running_tasks.append(transformed)
        elif status == STATUS_PENDING:
            pending_tasks.append(transformed)
        elif status in {STATUS_SUCCESS, STATUS_COMPLETED}:
            completed_tasks.append(transformed)
        elif status == STATUS_FAILED:
            failed_tasks.append(transformed)
    total_count = len(tasks)
    pending_count = len(pending_tasks)
    running_count = len(running_tasks)
    completed_count = len(completed_tasks)
    failed_count = len(failed_tasks)
    recent_completed = [
        {"id": item["id"], "title": item["title"], "result": "success", "resultText": "发布成功", "platform": item["platform"], "timeText": _calculate_elapsed_time(item.get("createdAt"), item.get("updatedAt")), "relativeTime": _format_relative_time(item.get("updatedAt"))}
        for item in completed_tasks[:5]
    ]
    recent_completed.extend(
        {"id": item["id"], "title": item["title"], "result": "failed", "resultText": "发布失败", "platform": item["platform"], "timeText": _calculate_elapsed_time(item.get("createdAt"), item.get("updatedAt")), "relativeTime": _format_relative_time(item.get("updatedAt"))}
        for item in failed_tasks[:3]
    )
    plugin_counts: dict[str, int] = {}
    for item in running_tasks:
        plugin_id = item.get("pluginId", item.get("platform", {}).get("id", ""))
        plugin_counts[plugin_id] = plugin_counts.get(plugin_id, 0) + 1
    platform_loads = [{"name": item.get("platform", {}).get("name", plugin_id), "accent": _get_platform_accent(plugin_id), "usagePercent": min(count * 25, 100), "statusText": f"{min(count * 25, 100)}%"} for plugin_id, count in plugin_counts.items() for item in running_tasks if item.get("pluginId") == plugin_id][: max(len(plugin_counts), 0)]
    filters = {"defaultValue": "all", "items": [{"value": "all", "label": "全部任务"}, {"value": "publish", "label": "发布任务"}]}
    return {"page": {"title": "任务队列", "subtitle": "管理发布任务和执行记录", "documentTitle": "Obsidian Publisher - 任务队列", "loadingText": "正在加载任务队列数据...", "emptyText": "当前筛选条件下没有任务", "filters": filters, "drawerDefaultTaskId": running_tasks[0]["id"] if running_tasks else (pending_tasks[0]["id"] if pending_tasks else None)}, "queueOverview": {"status": {"isPaused": False, "text": "队列运行中", "accent": "cyan", "parallelLabel": "并发", "activeWorkers": running_count, "maxWorkers": 4}, "summaryCards": [{"id": "running", "label": "运行中", "value": str(running_count), "badge": "实时", "icon": "clock", "accent": "cyan", "pulse": running_count > 0, "helperText": "正在执行的任务"}, {"id": "pending", "label": "等待中", "value": str(pending_count), "badge": "正常", "icon": "queue", "accent": "yellow", "pulse": False, "helperText": "排队等待的任务"}, {"id": "completed", "label": "已完成", "value": str(completed_count), "badge": "历史", "icon": "success", "accent": "green", "pulse": False, "helperText": "成功完成的任务"}, {"id": "failed", "label": "失败", "value": str(failed_count), "badge": "警告", "icon": "warning", "accent": "red", "pulse": failed_count > 0, "helperText": "执行失败的任务"}]}, "tasks": {"running": running_tasks, "pending": pending_tasks}, "platformLoads": platform_loads, "recentCompleted": recent_completed, "filters": filters, "summary": {"totalCount": total_count, "pendingCount": pending_count, "runningCount": running_count, "completedCount": completed_count, "failedCount": failed_count}, "meta": {"frozenAt": "P4-L3", "schemaVersion": "1.0.0"}}


def register_publish_routes(app: Flask) -> None:
    """Register task queue page routes."""

    # ========== Mock API (for frontend development) ==========

    @app.get("/api/mock/tasks/page-data")
    def get_task_queue_page_data():
        """Get task queue page data matching V1 contract."""
        return api_success({
            "__comment": "V1 snapshot for task queue page. Frozen at P4-L3.",
            "page": {
                "title": "任务队列",
                "subtitle": "实时监控和管理发布任务队列",
                "documentTitle": "Obsidian Publisher - 任务队列",
                "loadingText": "正在加载任务队列数据...",
                "emptyText": "当前筛选条件下没有任务"
            },
            "queueOverview": {
                "status": {
                    "isPaused": False,
                    "text": "队列运行中",
                    "accent": "cyan",
                    "parallelLabel": "并发",
                    "activeWorkers": 2,
                    "maxWorkers": 4
                },
                "summaryCards": [
                    {
                        "id": "running",
                        "label": "运行中",
                        "value": "2",
                        "badge": "实时",
                        "icon": "clock",
                        "accent": "cyan",
                        "pulse": True,
                        "helperText": "正在执行的任务",
                        "helperBadges": [
                            {"label": "2", "accent": "purple"},
                            {"label": "高", "accent": "red"}
                        ]
                    },
                    {
                        "id": "pending",
                        "label": "等待中",
                        "value": "5",
                        "badge": "正常",
                        "icon": "queue",
                        "accent": "yellow",
                        "pulse": False,
                        "helperText": "排队等待的任务"
                    }
                ]
            },
            "tasks": {
                "running": [
                    {
                        "id": "task-001",
                        "title": "发布「Python入门指南」到知乎专栏",
                        "taskType": {"value": "publish", "label": "发布任务"},
                        "platform": {
                            "id": "zhihu",
                            "name": "知乎专栏",
                            "accent": "blue"
                        },
                        "priority": "high",
                        "priorityLabel": "高优先级",
                        "progress": 75,
                        "elapsed": "00:02:30",
                        "currentStep": "正在上传封面图...",
                        "statusAccent": "cyan"
                    }
                ],
                "pending": [
                    {
                        "id": "task-002",
                        "title": "同步「生活随笔」到微信公众号",
                        "taskType": {"value": "sync", "label": "同步任务"},
                        "platform": {
                            "id": "wechat",
                            "name": "微信公众号",
                            "accent": "green"
                        },
                        "priority": "normal",
                        "priorityLabel": "普通优先级",
                        "queuePosition": 1,
                        "estimatedTime": "~5分钟"
                    }
                ]
            },
            "platformLoads": [
                {
                    "name": "微信公众号",
                    "accent": "green",
                    "usagePercent": 45,
                    "statusText": "45%"
                }
            ],
            "recentCompleted": [
                {
                    "id": "task-completed-001",
                    "title": "发布「技术文章」到 CSDN",
                    "result": "success",
                    "resultText": "发布成功",
                    "platform": {
                        "id": "csdn",
                        "name": "CSDN",
                        "accent": "red"
                    },
                    "timeText": "2分钟前",
                    "relativeTime": "刚刚"
                }
            ],
            "filters": {
                "defaultValue": "all",
                "items": [
                    {"value": "all", "label": "全部任务"},
                    {"value": "publish", "label": "发布任务"},
                    {"value": "sync", "label": "同步任务"}
                ]
            },
            "meta": {
                "frozenAt": "P4-L3",
                "schemaVersion": "1.0.0"
            }
        })

    # ========== Real API (consumes PublishService) ==========

    @app.get("/api/publish/tasks")
    @handle_route_errors(
        default_error_code="tasks_list_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def list_publish_tasks():
        """Get list of all publish tasks.

        Query Parameters:
            status: Filter by task status (optional)

        Returns:
            Task queue page data with tasks, summary, and metadata
        """
        services = get_services()
        publish_service = services.publish

        result = publish_service.list_tasks()
        tasks = result.get("tasks", [])

        # Transform to contract format
        contract_data = _transform_tasks_to_contract(tasks, services)

        return api_success(contract_data)

    @app.post("/api/publish/tasks")
    @handle_route_errors(
        default_error_code="task_create_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def create_publish_task():
        """Create a new publish task.

        Request Body:
            article_id: Article identifier to publish
            platform_id: Target platform ID (plugin_id is also accepted as alias)
            account_id: Account ID on the platform
            options: Additional publish options (optional)

        Returns:
            Created task details
        """
        payload = get_json_payload()
        services = get_services()
        publish_service = services.publish

        # Support both platform_id and plugin_id for backward compatibility
        plugin_id = str(payload.get("plugin_id") or payload.get("platform_id") or "").strip()
        article_id = str(payload.get("article_id") or "").strip()
        account_ids = _resolve_publish_account_ids(
            services,
            plugin_id,
            payload.get("account_id") or payload.get("account_ids"),
        )
        account_id = account_ids[0] if account_ids else str(payload.get("account_id") or "").strip()
        publish_mode = str(payload.get("publish_mode") or "draft").strip().lower() or "draft"
        request_payload = dict(payload.get("payload") or {})
        config = dict(payload.get("config") or payload.get("options") or {})
        article_path = str(
            payload.get("article_path")
            or request_payload.get("article_path")
            or ""
        ).strip()
        passthrough_payload = {
            key: value
            for key, value in payload.items()
            if key not in {
                "plugin_id",
                "platform_id",
                "account_id",
                "account_ids",
                "article_id",
                "article_path",
                "publish_mode",
                "payload",
                "config",
                "options",
            }
        }
        request_payload = _merge_publish_payload(passthrough_payload, request_payload)
        metadata = dict(payload.get("metadata") or {})

        if article_path:
            article_ref = _resolve_publish_article_reference(services, article_path)
            article_path = article_ref["file_path"]
            article_id = article_id or str(article_ref["article_id"])
            request_payload.setdefault("article_current_path", article_ref["current_path"])
            request_payload.setdefault("article_title", article_ref["title"])
            request_payload.setdefault("article_content_md5", article_ref["content_md5"])
            if not config.get("title") and not request_payload.get("title"):
                request_payload["title"] = article_ref["title"]
            metadata.setdefault("source_file_path", article_ref["file_path"])
            metadata.setdefault("vault_root", article_ref["vault_root"])
            metadata.setdefault("article_current_path", article_ref["current_path"])
            metadata.setdefault("article_title", article_ref["title"])
            metadata.setdefault("article_content_md5", article_ref["content_md5"])

        # For stub/testing scenarios, allow minimal payload
        # The service layer will handle full validation
        if plugin_id:
            payload = _build_publish_task_command(
                services,
                plugin_id=plugin_id,
                account_id=account_id,
                article_id=article_id or article_path,
                article_path=article_path,
                publish_mode=publish_mode,
                config=config,
                payload=request_payload,
                account_context=dict(payload.get("account_context") or {}),
                login_payload=dict(payload.get("login_payload") or {}),
                metadata=metadata,
            )

        result = publish_service.create_publish_task(payload)
        return api_success(result, status_code=201)

    @app.get("/api/publish/tasks/<task_id>")
    @handle_route_errors(
        default_error_code="task_get_error",
        exception_map={
            ValueError: ("invalid_task_id", 400),
            KeyError: ("task_not_found", 404),
            RuntimeError: ("service_error", 500),
        },
    )
    def get_publish_task(task_id: str):
        """Get details of a specific publish task.

        Args:
            task_id: Unique task identifier

        Query Parameters:
            refresh: Force refresh from storage (optional, default: false)

        Returns:
            Task details with current status
        """
        services = get_services()
        publish_service = services.publish

        refresh = request.args.get("refresh", "false").lower() == "true"

        result = publish_service.get_task(task_id, refresh=refresh)
        return api_success(result)

    @app.post("/api/publish/tasks/<task_id>/continue")
    @handle_route_errors(
        default_error_code="task_continue_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            KeyError: ("task_not_found", 404),
            RuntimeError: ("service_error", 500),
        },
    )
    def continue_publish_task(task_id: str):
        """Continue a paused or waiting publish task (challenge response).

        Args:
            task_id: Unique task identifier

        Request Body:
            challenge_response: Response to the challenge (optional)
            action: Action to take (optional)

        Returns:
            Updated task details
        """
        payload = get_json_payload()
        services = get_services()
        publish_service = services.publish

        result = publish_service.continue_challenge(task_id, payload)
        return api_success(result)

    # ========== Publish Configuration APIs ==========

    @app.get("/api/publish/plugins/<plugin_id>/accounts")
    def get_plugin_accounts(plugin_id: str):
        """获取指定插件的账号列表

        Args:
            plugin_id: 插件 ID

        Returns:
            该插件下的所有账号列表
        """
        # 测试插件返回模拟账号
        if plugin_id == "plugin-test-publish":
            accounts = [
                {
                    "account_id": "gh_3a2b4c",
                    "plugin_id": plugin_id,
                    "display_name": "技术笔记",
                    "description": "技术分享账号",
                    "is_default": True,
                    "active": True
                },
                {
                    "account_id": "gh_5d6e7f",
                    "plugin_id": plugin_id,
                    "display_name": "生活随笔",
                    "description": "生活记录账号",
                    "is_default": False,
                    "active": True
                },
                {
                    "account_id": "gh_8i9j0k",
                    "plugin_id": plugin_id,
                    "display_name": "产品思考",
                    "description": "产品设计账号",
                    "is_default": False,
                    "active": False
                }
            ]
            return api_success(accounts)

        try:
            services = get_services()
            accounts_service = services.accounts
            accounts = accounts_service.list_accounts_by_plugin(plugin_id)

            if not accounts:
                # 返回空列表，前端会提示"请先添加账号"
                return api_success([])

            return api_success(accounts)
        except Exception as exc:
            # 如果服务不可用，返回模拟数据
            return api_success([
                {
                    "account_id": "default_account",
                    "plugin_id": plugin_id,
                    "display_name": "默认账号",
                    "description": "默认发布账号",
                    "is_default": True,
                    "active": True
                }
            ])

    @app.get("/api/publish/plugins")
    @handle_route_errors(
        default_error_code="plugins_list_error",
        exception_map={
            RuntimeError: ("service_error", 500),
        },
    )
    def list_publish_plugins():
        """获取可用于发布的插件列表

        Returns:
            已安装的发布插件列表
        """
        services = get_services()
        plugin_manager = services.plugin_manager

        plugins = []
        publish_capabilities = {"publish_draft", "create_draft", "publish", "publish_one_click"}

        for plugin_summary in plugin_manager.list_plugins():
            plugin_id = str(
                plugin_summary.get("plugin_id")
                or plugin_summary.get("id")
                or ""
            ).strip()
            if not plugin_id:
                continue
            if str(plugin_summary.get("status") or "").lower() == "disabled":
                continue

            try:
                details = plugin_manager.get_plugin_details(plugin_id)
            except Exception as exc:
                print(f"[发布] 获取插件 {plugin_id} 信息失败: {exc}")
                continue

            manifest = details.get("manifest", {}) if isinstance(details, dict) else {}
            raw_manifest = manifest.get("raw", manifest) if isinstance(manifest, dict) else {}
            publish_config = raw_manifest.get("publishConfig", {}) if isinstance(raw_manifest, dict) else {}
            manifest_capabilities = set(plugin_summary.get("manifest_capabilities") or [])
            runtime_capabilities = set((plugin_summary.get("capabilities") or {}).keys())
            if not publish_config and not (manifest_capabilities | runtime_capabilities) & publish_capabilities:
                continue

            plugins.append({
                "id": plugin_id,
                "name": manifest.get("name", plugin_summary.get("name", plugin_id)),
                "version": manifest.get("version", plugin_summary.get("version", "1.0.0")),
                "platform": manifest.get("platform", plugin_summary.get("platform", plugin_id)),
                "description": raw_manifest.get("description", manifest.get("description", "")) if isinstance(raw_manifest, dict) else "",
                "capabilities": sorted(manifest_capabilities | runtime_capabilities),
            })

        return api_success(plugins)

    @app.get("/api/publish/plugins/<plugin_id>/config")
    def get_plugin_publish_config(plugin_id: str):
        """获取插件的发布配置

        Args:
            plugin_id: 插件 ID

        Returns:
            发布配置，包含标准字段、扩展字段和平台扩展设置
        """
        # 测试插件配置（用于开发测试）
        test_plugin_config = {
            "standardFields": ["title", "cover", "digest", "tags"],
            "extendedFields": [
                {
                    "key": "article_type",
                    "label": "文章类型",
                    "type": "radio",
                    "required": True,
                    "options": [
                        {"value": "original", "label": "原创"},
                        {"value": "repost", "label": "转载"},
                        {"value": "translated", "label": "翻译"}
                    ],
                    "default": "original"
                },
                {
                    "key": "category",
                    "label": "文章分类",
                    "type": "select",
                    "dynamic": True,
                    "source": {"endpoint": "/categories"},
                    "placeholder": "选择文章分类"
                },
                {
                    "key": "activities",
                    "label": "参与活动",
                    "type": "multi-select",
                    "dynamic": True,
                    "source": {"endpoint": "/activities"},
                    "description": "选择要参与的平台活动"
                },
                {
                    "key": "allow_reprint",
                    "label": "允许转载",
                    "type": "toggle",
                    "default": False,
                    "children": [
                        {
                            "key": "reprint_price",
                            "label": "转载费用（元）",
                            "type": "number",
                            "min": 0,
                            "max": 1000,
                            "step": 1
                        }
                    ]
                },
                {
                    "key": "reward",
                    "label": "开启赞赏",
                    "type": "toggle",
                    "default": False
                },
                {
                    "key": "original_url",
                    "label": "原文链接",
                    "type": "text",
                    "placeholder": "转载文章请填写原文链接"
                },
                {
                    "key": "keywords",
                    "label": "关键词",
                    "type": "tag-input",
                    "maxTags": 5,
                    "placeholder": "输入关键词后按回车"
                },
                {
                    "key": "word_count_info",
                    "label": "字数统计",
                    "type": "info-block",
                    "variant": "info",
                    "content": "平台建议文章字数在 1000-5000 字之间"
                }
            ],
            "platformExtensions": _get_platform_extensions_config()
        }

        # 如果是测试插件，直接返回配置
        if plugin_id == "plugin-test-publish":
            return api_success(test_plugin_config)

        try:
            services = get_services()
            if not services:
                return api_error("服务未初始化", code="service_error", status_code=500)

            plugin_manager = services.plugin_manager
            if not plugin_manager:
                return api_error("插件管理器未初始化", code="service_error", status_code=500)

            # 使用 get_plugin_details 获取完整的插件信息
            try:
                details = plugin_manager.get_plugin_details(plugin_id)
            except Exception:
                return api_error(f"插件不存在: {plugin_id}", code="plugin_not_found", status_code=404)

            manifest = details.get("manifest", {})
            # 从 manifest.raw 获取原始的 publishConfig
            raw_manifest = manifest.get("raw", manifest)
            publish_config = raw_manifest.get("publishConfig", {}) if isinstance(raw_manifest, dict) else {}

            # 构建配置
            config = {
                "standardFields": publish_config.get("standardFields", []),
                "extendedFields": publish_config.get("extendedFields", []),
                "platformExtensions": _get_platform_extensions_config()
            }

            return api_success(config)

        except Exception as exc:
            import traceback
            traceback.print_exc()  # 打印完整堆栈到控制台
            # 如果出现异常，对于测试插件返回配置，否则返回错误
            if plugin_id == "plugin-test-publish":
                return api_success(test_plugin_config)
            return api_error(f"{type(exc).__name__}: {str(exc)}", code="plugin_config_error", status_code=500)

    @app.get("/api/publish/plugins/<plugin_id>/options")
    @handle_route_errors(
        default_error_code="plugin_options_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            KeyError: ("plugin_not_found", 404),
            RuntimeError: ("service_error", 500),
        },
    )
    def get_plugin_dynamic_options(plugin_id: str):
        """获取插件的动态选项

        Args:
            plugin_id: 插件 ID
            field: 字段名称 (query parameter)

        Returns:
            动态选项列表
        """
        field = request.args.get("field")
        if not field:
            return api_error("缺少 field 参数", code="missing_field", status_code=400)

        services = get_services()
        plugin_manager = services.plugin_manager

        try:
            record = plugin_manager.get_plugin_record(plugin_id)
            if not record:
                return api_error(f"插件不存在: {plugin_id}", code="plugin_not_found", status_code=404)

            # TODO: 调用插件的动态选项接口
            # 目前返回模拟数据
            if plugin_id == "plugin-test-publish":
                if field == "category":
                    options = [
                        {"value": "tech", "label": "技术"},
                        {"value": "life", "label": "生活"},
                        {"value": "study", "label": "学习"},
                        {"value": "work", "label": "职场"},
                        {"value": "other", "label": "其他"}
                    ]
                elif field == "activities":
                    options = [
                        {"value": "activity_001", "label": "2024 年度创作者挑战赛"},
                        {"value": "activity_002", "label": "技术征文活动"},
                        {"value": "activity_003", "label": "新人扶持计划"},
                        {"value": "activity_004", "label": "优质内容激励"}
                    ]
                else:
                    options = []
            elif plugin_id == "plugin-mp.weixin.qq.com" and field == "thumb_media_id":
                options = [
                    {"value": "media_001", "label": "封面图1"},
                    {"value": "media_002", "label": "封面图2"},
                    {"value": "media_003", "label": "封面图3"}
                ]
            elif plugin_id == "plugin-blog.csdn.net" and field == "activity_id":
                options = [
                    {"value": "activity_001", "label": "创作者挑战赛"},
                    {"value": "activity_002", "label": "技术征文活动"},
                    {"value": "activity_003", "label": "年度总结活动"}
                ]
            elif field == "category":
                options = [
                    {"value": "tech", "label": "技术"},
                    {"value": "life", "label": "生活"},
                    {"value": "study", "label": "学习"}
                ]
            else:
                options = []

            return api_success({"options": options})

        except KeyError:
            # 返回测试插件的动态选项（用于开发测试）
            if plugin_id == "plugin-test-publish":
                if field == "category":
                    options = [
                        {"value": "tech", "label": "技术"},
                        {"value": "life", "label": "生活"},
                        {"value": "study", "label": "学习"},
                        {"value": "work", "label": "职场"},
                        {"value": "other", "label": "其他"}
                    ]
                elif field == "activities":
                    options = [
                        {"value": "activity_001", "label": "2024 年度创作者挑战赛"},
                        {"value": "activity_002", "label": "技术征文活动"},
                        {"value": "activity_003", "label": "新人扶持计划"},
                        {"value": "activity_004", "label": "优质内容激励"}
                    ]
                else:
                    options = []
                return api_success({"options": options})
            return api_success({"options": []})

    @app.post("/api/publish/execute")
    def execute_publish():
        """执行发布

        Request Body:
            plugin_id: 插件 ID
            account_ids: 账号 ID 列表（支持多选）
            file_paths: 待发布文件路径列表
            config: 发布配置（标准字段 + 扩展字段 + 平台扩展设置）

        Returns:
            发布结果
        """
        payload = get_json_payload()

        services = get_services()
        plugin_id = str(payload.get("plugin_id") or payload.get("platform_id") or "").strip()
        account_ids = _resolve_publish_account_ids(
            services,
            plugin_id,
            payload.get("account_ids") or payload.get("account_id"),
        )
        file_paths = _coerce_string_list(payload.get("file_paths") or payload.get("file_path"))
        config = dict(payload.get("config") or {})
        publish_type = str(payload.get("publish_type") or "draft").strip().lower() or "draft"
        publish_strategy = str(
            payload.get("publish_strategy")
            or config.get("publish_strategy")
            or "openapi_then_browser"
        ).strip().lower() or "openapi_then_browser"
        config.setdefault("publish_strategy", publish_strategy)

        if not plugin_id:
            return api_error("缺少 plugin_id", code="missing_plugin_id", status_code=400)

        if not account_ids:
            return api_error("请至少选择一个发布账号", code="missing_account_ids", status_code=400)

        if not file_paths:
            return api_error("请选择要发布的文件", code="missing_file_paths", status_code=400)

        # 检查是否设置了定时发布
        scheduled_time = (
            str(payload.get("scheduled_time") or "").strip()
            or str(config.get("platform_ext_scheduledPublish") or "").strip()
        )
        if scheduled_time:
            # TODO: 创建定时任务
            return api_success({
                "scheduled": True,
                "scheduled_time": scheduled_time,
                "task_id": f"task_{hash(str(file_paths)) % 100000}",
                "account_count": len(account_ids)
            })

        results = []
        publish_mode = "draft" if publish_type == "draft" else "one_click"
        for file_path in file_paths:
            resolved_file_path = str(Path(file_path).expanduser().resolve(strict=False))
            for account_id in account_ids:
                try:
                    article_ref = _resolve_publish_article_reference(services, file_path)
                    resolved_file_path = article_ref["file_path"]
                    command_payload: dict[str, Any] = {
                        "publish_strategy": publish_strategy,
                        "article_current_path": article_ref["current_path"],
                        "article_title": article_ref["title"],
                        "article_content_md5": article_ref["content_md5"],
                    }
                    if not config.get("title"):
                        command_payload["title"] = article_ref["title"]
                    command = _build_publish_task_command(
                        services,
                        plugin_id=plugin_id,
                        account_id=str(account_id),
                        article_id=article_ref["article_id"],
                        article_path=resolved_file_path,
                        publish_mode=publish_mode,
                        config=config,
                        payload=command_payload,
                        metadata={
                            "trigger_source": "publish_execute",
                            "task_type": "publish",
                            "source_file_path": resolved_file_path,
                            "publish_strategy": publish_strategy,
                            "vault_root": article_ref["vault_root"],
                            "article_current_path": article_ref["current_path"],
                            "article_title": article_ref["title"],
                            "article_content_md5": article_ref["content_md5"],
                        },
                    )
                    task_result = services.publish.create_publish_task(command)
                    task = task_result.get("task", {}) if isinstance(task_result, dict) else {}
                    record = task_result.get("record", {}) if isinstance(task_result, dict) else {}
                    plugin_response = task_result.get("plugin_response", {}) if isinstance(task_result, dict) else {}
                    result_payload = plugin_response.get("result", {}) if isinstance(plugin_response, dict) else {}
                    draft_id = (
                        record.get("draft_id")
                        or result_payload.get("draft_id")
                        or result_payload.get("draft_media_id")
                    )
                    status = _publish_result_status(task_result) if isinstance(task_result, dict) else STATUS_FAILED
                    success = status in {STATUS_SUCCESS, STATUS_COMPLETED}
                    waiting_challenge = status == STATUS_WAITING_CHALLENGE
                    results.append({
                        "file_path": resolved_file_path,
                        "account_id": account_id,
                        "article_id": article_ref["article_id"],
                        "success": success,
                        "waiting_challenge": waiting_challenge,
                        "task_id": task.get("task_id"),
                        "record_id": record.get("record_id"),
                        "status": status,
                        "draft_id": draft_id,
                        "draft_media_id": result_payload.get("draft_media_id") if isinstance(result_payload, dict) else None,
                        "title": result_payload.get("title") if isinstance(result_payload, dict) else None,
                        "error": task_result.get("error") if isinstance(task_result, dict) else None,
                        "result": task_result,
                    })
                except Exception as exc:
                    results.append({
                        "file_path": resolved_file_path,
                        "account_id": account_id,
                        "success": False,
                        "waiting_challenge": False,
                        "status": STATUS_FAILED,
                        "error": str(exc),
                    })

        success_count = sum(1 for r in results if r.get("success"))
        waiting_challenge_count = sum(1 for r in results if r.get("waiting_challenge"))
        failed_count = sum(
            1 for r in results
            if not r.get("success") and not r.get("waiting_challenge")
        )

        return api_success({
            "publish_type": publish_type,
            "publish_strategy": publish_strategy,
            "success_count": success_count,
            "waiting_challenge_count": waiting_challenge_count,
            "failed_count": failed_count,
            "total_count": len(results),
            "results": results
        })

    @app.get("/api/publish/platform-extensions")
    @handle_route_errors(
        default_error_code="platform_extensions_error",
        exception_map={
            RuntimeError: ("service_error", 500),
        },
    )
    def get_platform_extensions():
        """获取平台扩展设置配置

        Returns:
            平台扩展设置配置
        """
        return api_success(_get_platform_extensions_config())

    @app.post("/api/publish/platform-extensions")
    @handle_route_errors(
        default_error_code="platform_extensions_save_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("service_error", 500),
        },
    )
    def save_platform_extensions():
        """保存平台扩展设置（用户偏好）

        Request Body:
            平台扩展设置键值对

        Returns:
            保存结果
        """
        payload = get_json_payload()
        # TODO: 保存到用户配置
        return api_success({"saved": True})

    @app.get("/api/publish/standard-fields")
    @handle_route_errors(
        default_error_code="standard_fields_error",
        exception_map={
            RuntimeError: ("service_error", 500),
        },
    )
    def get_standard_fields():
        """获取标准字段配置

        Returns:
            标准字段配置
        """
        return api_success(_get_standard_fields_config())
