from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from flask import Flask

from src.main.web.routes.utils import api_success, get_services

ACTIVE_TASK_STATUSES = {"pending", "running", "waiting_challenge"}
RUNNING_TASK_STATUSES = {"running", "waiting_challenge"}
PLATFORM_LABELS = {
    "mp.weixin.qq.com": "微信公众号",
    "weixin": "微信公众号",
    "weixinmp": "微信公众号",
    "zhihu.com": "知乎",
    "zhuanlan.zhihu.com": "知乎",
    "csdn.net": "CSDN",
    "juejin.cn": "稀土掘金",
    "juejin": "稀土掘金",
    "xiaohongshu.com": "小红书",
    "xhs": "小红书",
    "bilibili.com": "哔哩哔哩",
    "bilibili": "哔哩哔哩",
}
PLATFORM_ACCENTS = {
    "微信公众号": "green",
    "知乎": "blue",
    "CSDN": "orange",
    "稀土掘金": "cyan",
    "小红书": "pink",
    "哔哩哔哩": "violet",
}


def _field(payload: Any, key: str, default: Any = None) -> Any:
    if isinstance(payload, dict):
        return payload.get(key, default)
    return getattr(payload, key, default)


def _parse_iso(value: Any) -> datetime | None:
    normalized = str(value or "").strip()
    if not normalized:
        return None
    try:
        return datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError:
        return None


def _platform_label(platform: Any) -> str:
    normalized = str(platform or "").strip().lower()
    if not normalized:
        return "未命名平台"
    if normalized in PLATFORM_LABELS:
        return PLATFORM_LABELS[normalized]

    host = normalized.replace("_", ".").replace("-", ".")
    if host in PLATFORM_LABELS:
        return PLATFORM_LABELS[host]

    parts = [part for part in host.split(".") if part]
    if len(parts) >= 2:
        key = ".".join(parts[-2:])
        if key in PLATFORM_LABELS:
            return PLATFORM_LABELS[key]

    return normalized.replace(".", " ").replace("_", " ").strip().title()


def _build_health(stats: dict[str, Any]) -> dict[str, str]:
    if stats.get("plugin_failures", 0) or stats.get("tasks_failed", 0) or stats.get("messages_critical", 0):
        return {
            "status": "risk",
            "label": "需要人工介入",
            "detail": "存在失败任务、插件异常或高优先级消息，建议先处理风险再继续推进。",
        }
    if stats.get("tasks_in_queue", 0) or stats.get("messages_pending", 0):
        return {
            "status": "attention",
            "label": "系统运行中",
            "detail": "主链路可用，但仍有任务或消息在流转，建议优先观察队列与 challenge。",
        }
    return {
        "status": "healthy",
        "label": "系统运行正常",
        "detail": "当前没有明显阻塞项，可以继续推进账号、内容和发布链路。",
    }


def _build_platform_summary(
    plugins: list[dict[str, Any]],
    accounts: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    plugins_by_id = {str(plugin.get("plugin_id") or ""): plugin for plugin in plugins}
    groups: dict[str, dict[str, Any]] = {}

    def ensure_group(platform_value: Any, plugin_id: str | None = None) -> dict[str, Any]:
        platform_key = str(platform_value or plugin_id or "unknown").strip() or "unknown"
        group = groups.get(platform_key)
        if group is None:
            label = _platform_label(platform_key)
            group = {
                "platform_key": platform_key,
                "platform_label": label,
                "accent": PLATFORM_ACCENTS.get(label, "violet"),
                "plugin_ids": set(),
                "plugin_count": 0,
                "loaded_count": 0,
                "disabled_count": 0,
                "account_count": 0,
                "active_account_count": 0,
                "task_queue_count": 0,
                "running_task_count": 0,
                "challenge_task_count": 0,
                "success_task_count": 0,
                "failed_task_count": 0,
                "pending_message_count": 0,
                "critical_message_count": 0,
            }
            groups[platform_key] = group
        return group

    for plugin in plugins:
        plugin_id = str(plugin.get("plugin_id") or "").strip()
        platform_value = plugin.get("platform") or plugin_id
        group = ensure_group(platform_value, plugin_id)
        if plugin_id not in group["plugin_ids"]:
            group["plugin_ids"].add(plugin_id)
            group["plugin_count"] += 1
        status = str(plugin.get("status") or "").strip().lower()
        if status == "loaded":
            group["loaded_count"] += 1
        if status == "disabled":
            group["disabled_count"] += 1

    for account in accounts:
        plugin_id = str(account.get("plugin_id") or "").strip()
        plugin = plugins_by_id.get(plugin_id, {})
        group = ensure_group(plugin.get("platform") or plugin_id, plugin_id)
        group["account_count"] += 1
        if account.get("active"):
            group["active_account_count"] += 1

    for task in tasks:
        plugin_id = str(task.get("plugin_id") or "").strip()
        plugin = plugins_by_id.get(plugin_id, {})
        group = ensure_group(plugin.get("platform") or plugin_id, plugin_id)
        status = str(task.get("status") or "").strip().lower()
        if status in ACTIVE_TASK_STATUSES:
            group["task_queue_count"] += 1
        if status in RUNNING_TASK_STATUSES:
            group["running_task_count"] += 1
        if status == "waiting_challenge":
            group["challenge_task_count"] += 1
        if status == "success":
            group["success_task_count"] += 1
        if status == "failed":
            group["failed_task_count"] += 1

    for message in messages:
        plugin_id = str(message.get("plugin_id") or "").strip()
        plugin = plugins_by_id.get(plugin_id, {})
        group = ensure_group(plugin.get("platform") or plugin_id, plugin_id)
        if str(message.get("status") or "").strip().lower() == "pending":
            group["pending_message_count"] += 1
        if str(message.get("level") or "").strip().lower() in {"error", "critical"}:
            group["critical_message_count"] += 1

    cards: list[dict[str, Any]] = []
    for group in groups.values():
        account_count = int(group["account_count"])
        active_accounts = int(group["active_account_count"])
        pending_messages = int(group["pending_message_count"])
        queue_tasks = int(group["task_queue_count"])
        running_tasks = int(group["running_task_count"])
        success_tasks = int(group["success_task_count"])
        challenge_tasks = int(group["challenge_task_count"])
        failed_tasks = int(group["failed_task_count"])
        disabled_count = int(group["disabled_count"])

        if failed_tasks or pending_messages or disabled_count:
            status = "warning"
            status_label = "需关注"
        elif queue_tasks:
            status = "busy"
            status_label = "处理中"
        elif account_count == 0:
            status = "idle"
            status_label = "待配置"
        else:
            status = "online"
            status_label = "在线"

        if pending_messages:
            stat_label = "待处理消息"
            stat_value = f"{pending_messages} 条"
            stat_meta = "包含 challenge / 警告回推"
        elif queue_tasks:
            stat_label = "队列任务"
            stat_value = f"{queue_tasks} 个"
            stat_meta = f"运行中 {running_tasks} / challenge {challenge_tasks}"
        elif success_tasks:
            stat_label = "成功发布"
            stat_value = f"{success_tasks} 次"
            stat_meta = f"{account_count} 个账号已接入"
        else:
            stat_label = "接入账号"
            stat_value = f"{account_count} 个"
            stat_meta = "等待任务进入队列" if account_count else "尚未配置账号"

        cards.append(
            {
                "platform": group["platform_key"],
                "platform_label": group["platform_label"],
                "accent": group["accent"],
                "plugin_count": group["plugin_count"],
                "account_count": account_count,
                "active_account_count": active_accounts,
                "status": status,
                "status_label": status_label,
                "stat_label": stat_label,
                "stat_value": stat_value,
                "stat_meta": stat_meta,
                "progress_percent": 0 if account_count == 0 else round(active_accounts / account_count * 100),
                "progress_label": f"账号激活度 {active_accounts}/{account_count}" if account_count else "尚未配置账号",
                "route": "/messages" if pending_messages else "/publish" if queue_tasks else "/accounts",
            }
        )

    return sorted(
        cards,
        key=lambda item: (
            {"warning": 0, "busy": 1, "online": 2, "idle": 3}.get(item["status"], 9),
            -int(item["account_count"]),
            item["platform_label"],
        ),
    )


def _build_activity_feed(
    tasks: list[dict[str, Any]],
    messages: list[dict[str, Any]],
    failures: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []

    for task in tasks[:8]:
        status = str(task.get("status") or "").strip().lower()
        if status == "success":
            tone = "success"
            title = f"发布任务 {task.get('task_id') or '-'} 已完成"
        elif status == "failed":
            tone = "danger"
            title = f"发布任务 {task.get('task_id') or '-'} 执行失败"
        elif status == "waiting_challenge":
            tone = "warning"
            title = f"任务 {task.get('task_id') or '-'} 等待人工继续"
        elif status == "running":
            tone = "info"
            title = f"任务 {task.get('task_id') or '-'} 正在运行"
        else:
            tone = "info"
            title = f"任务 {task.get('task_id') or '-'} 已进入队列"

        items.append(
            {
                "kind": tone,
                "title": title,
                "detail": " / ".join(
                    [
                        str(task.get("plugin_id") or "unknown-plugin"),
                        str(task.get("account_id") or "unknown-account"),
                    ]
                ),
                "timestamp": task.get("updated_at") or task.get("created_at"),
                "route": f"/publish/{task.get('task_id')}",
            }
        )

    for message in messages[:8]:
        level = str(message.get("level") or "").strip().lower()
        tone = "danger" if level in {"error", "critical"} else "warning" if level == "warning" else "info"
        items.append(
            {
                "kind": tone,
                "title": str(message.get("title") or message.get("message_id") or "收到插件消息"),
                "detail": str(message.get("message") or message.get("plugin_id") or "插件回推消息"),
                "timestamp": message.get("created_at"),
                "route": f"/messages/{message.get('message_id')}",
            }
        )

    for failure in failures[:3]:
        items.append(
            {
                "kind": "danger",
                "title": f"插件加载失败：{failure.get('error_code') or 'plugin_load_error'}",
                "detail": str(failure.get("message") or failure.get("source_path") or "请检查插件目录或缓存副本"),
                "timestamp": failure.get("created_at"),
                "route": "/plugins",
            }
        )

    fallback = datetime.min.replace(tzinfo=timezone.utc)
    items.sort(key=lambda item: _parse_iso(item.get("timestamp")) or fallback, reverse=True)
    return items[:6]


def _build_overview_payload():
    services = get_services()
    plugins_snapshot = services.plugin_manager.snapshot()
    accounts = services.accounts.list_all_accounts()
    articles = list(services.articles.list_articles())
    tasks_payload = services.publish.list_tasks()
    messages_payload = services.publish.list_plugin_messages()

    plugins = plugins_snapshot.get("plugins", [])
    tasks = tasks_payload.get("tasks", [])
    messages = messages_payload.get("messages", [])
    failures = plugins_snapshot.get("failures", [])

    running_tasks = [task for task in tasks if task.get("status") in RUNNING_TASK_STATUSES]
    pending_tasks = [task for task in tasks if task.get("status") == "pending"]
    active_tasks = [task for task in tasks if task.get("status") in ACTIVE_TASK_STATUSES]
    success_tasks = [task for task in tasks if task.get("status") == "success"]
    failed_tasks = [task for task in tasks if task.get("status") == "failed"]
    pending_messages = [message for message in messages if message.get("status") == "pending"]
    critical_messages = [
        message
        for message in messages
        if str(message.get("level") or "").strip().lower() in {"error", "critical"}
    ]
    published_articles = [article for article in articles if list(_field(article, "published_platforms") or [])]
    connected_platforms = {
        str(plugin.get("platform") or "").strip()
        for plugin in plugins
        if str(plugin.get("status") or "").strip().lower() == "loaded"
    }
    completed_task_count = len(success_tasks) + len(failed_tasks)
    publish_success_rate = (
        round(len(success_tasks) / completed_task_count * 100, 1)
        if completed_task_count
        else None
    )

    stats = {
        "plugins_loaded": len(plugins),
        "plugin_failures": len(failures),
        "accounts_total": len(accounts),
        "accounts_active": sum(1 for account in accounts if account.get("active")),
        "articles_total": len(articles),
        "articles_published": len(published_articles),
        "tasks_total": len(tasks),
        "tasks_pending": len(pending_tasks),
        "tasks_running": len(running_tasks),
        "tasks_in_queue": len(active_tasks),
        "tasks_success": len(success_tasks),
        "tasks_failed": len(failed_tasks),
        "messages_pending": len(pending_messages),
        "messages_critical": len(critical_messages),
        "platforms_connected": len(connected_platforms),
        "publish_success_rate": publish_success_rate,
    }

    return {
        "stats": stats,
        "health": _build_health(stats),
        "platform_summary": _build_platform_summary(plugins, accounts, tasks, pending_messages),
        "activity_feed": _build_activity_feed(tasks, pending_messages, failures),
        "recent_failures": failures[:5],
        "recent_tasks": tasks[:5],
        "recent_messages": pending_messages[:5],
    }


def register_analytics_routes(app: Flask) -> None:
    @app.get("/api/overview")
    def api_overview():
        return api_success(_build_overview_payload())

    @app.get("/api/analytics/summary")
    def api_analytics_summary():
        return api_success(
            {
                "status": "placeholder",
                "summary": _build_overview_payload()["stats"],
            }
        )
