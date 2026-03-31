"""
Task Queue API Implementation

Provides page data for the task queue page.
Frozen at P4-L3 contract.

Also provides real publish task API endpoints.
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

# Status configuration
STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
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
    return accent_map.get(plugin_id.lower(), "blue")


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
        article_id = payload.get("article_id")
        platform_id = payload.get("platform_id") or payload.get("plugin_id")
        account_id = payload.get("account_id")

        # For stub/testing scenarios, allow minimal payload
        # The service layer will handle full validation
        if platform_id:
            payload["platform_id"] = platform_id
        if account_id:
            payload["account_id"] = account_id
        if article_id:
            payload["article_id"] = article_id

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
