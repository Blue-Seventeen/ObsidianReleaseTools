from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Any

from flask import Flask, render_template, jsonify

from src.main.web.routes.utils import api_success, api_error, get_services


# 页面路由配置
PAGE_ROUTES = {
    "overview": {
        "title": "全局概览",
        "template": "global_overview_shell.html",
        "url_prefix": "",
    },
    "analytics": {
        "title": "数据分析",
        "template": "data_analysis_page.html",
        "url_prefix": "",
    },
    "accounts": {
        "title": "账号管理",
        "template": "account_management_page.html",
        "url_prefix": "",
    },
    "articles": {
        "title": "资源仓库",
        "template": "resource_repository_page.html",
        "url_prefix": "",
    },
    "publish": {
        "title": "任务队列",
        "template": "task_queue_page.html",
        "url_prefix": "",
    },
    "plugins": {
        "title": "插件管理",
        "template": "plugin_management_page.html",
        "url_prefix": "",
    },
    "quotas": {
        "title": "配额管理",
        "template": "quota_management_page.html",
        "url_prefix": "",
    },
    "messages": {
        "title": "消息中心",
        "template": "message_center_page.html",
        "url_prefix": "",
    },
    "settings": {
        "title": "系统设置",
        "template": "system_settings_page.html",
        "url_prefix": "",
    },
}


def register_console_routes(app: Flask) -> None:
    """Register console routes including all page routes and API endpoints."""

    # ========================================
    # 页面路由
    # ========================================

    @app.get("/")
    @app.get("/overview")
    def overview():
        return render_template("global_overview_shell.html", page_key="overview")

    @app.get("/analytics")
    def analytics():
        return render_template("data_analysis_page.html", page_key="analytics")

    @app.get("/accounts")
    def accounts():
        return render_template("account_management_page.html", page_key="accounts")

    @app.get("/articles")
    @app.get("/resources")  # 兼容参考前端的 /resources 路由
    def resources():
        return render_template("resource_repository_page.html", page_key="articles")

    @app.get("/publish")
    @app.get("/tasks")  # 兼容参考前端的 /tasks 路由
    def tasks():
        return render_template("task_queue_page.html", page_key="publish")

    @app.get("/messages")
    def messages():
        return render_template("message_center_page.html", page_key="messages")

    @app.get("/quotas")
    def quotas():
        return render_template("quota_management_page.html", page_key="quotas")

    @app.get("/plugins")
    def plugins():
        return render_template("plugin_management_page.html", page_key="plugins")

    @app.get("/plugin-management")  # 别名路由
    def plugin_management_alias():
        return render_template("plugin_management_page.html", page_key="plugins")

    @app.get("/plugins/<plugin_id>")
    def plugin_detail(plugin_id: str):
        return render_template("plugin_management_page.html", page_key="plugins", plugin_id=plugin_id)

    @app.get("/settings")
    def settings():
        return render_template("system_settings_page.html", page_key="settings")

    # ========================================
    # Partials 路由（用于动态加载工作区）
    # ========================================

    @app.get("/partials/sidebar")
    def sidebar():
        return render_template("global_overview_sidebar.html")

    @app.get("/partials/workspace")
    def workspace():
        return render_template("global_overview_workspace.html")

    @app.get("/partials/data-analysis-workspace")
    def data_analysis_workspace():
        return render_template("data_analysis_workspace.html")

    @app.get("/partials/account-management-workspace")
    def account_management_workspace():
        return render_template("account_management_workspace.html")

    @app.get("/partials/resource-repository-workspace")
    def resource_repository_workspace():
        return render_template("resource_repository_workspace.html")

    @app.get("/partials/quota-management-workspace")
    def quota_management_workspace():
        return render_template("quota_management_workspace.html")

    @app.get("/partials/task-queue-workspace")
    def task_queue_workspace():
        return render_template("task_queue_workspace.html")

    @app.get("/partials/message-center-workspace")
    def message_center_workspace():
        return render_template("message_center_workspace.html")

    @app.get("/partials/plugin-management-workspace")
    def plugin_management_workspace():
        return render_template("plugin_management_workspace.html")

    @app.get("/partials/system-settings-workspace")
    def system_settings_workspace():
        return render_template("system_settings_workspace.html")

    # ========================================
    # API 端点
    # ========================================

    @app.get("/api/mock/overview/page-data")
    def api_overview_page_data():
        """Get overview page data matching V1 contract."""
        try:
            services = get_services()
            analytics_service = services.analytics

            # Get overview cards for metrics
            overview_result = analytics_service.get_overview_cards()

            # Check if service call was successful
            if not overview_result.get("ok"):
                error_info = overview_result.get("error", {})
                return api_error(
                    error_info.get("message", "Failed to get overview data"),
                    code=error_info.get("code", "overview_error")
                )

            # Build contract response
            contract_data = _build_overview_contract_data(overview_result["result"])
            return api_success(contract_data)

        except RuntimeError as e:
            return api_error(f"No active repository context: {str(e)}", code="no_context")
        except Exception as e:
            return api_error(f"Failed to get overview data: {str(e)}", code="overview_error")


# =============================================================================
# Overview Contract Data Builder
# =============================================================================

def _build_overview_contract_data(overview_data: dict) -> dict:
    """Build overview page data matching V1 contract.

    Args:
        overview_data: Overview cards data from analytics service

    Returns:
        Full overview page contract data
    """
    cards = overview_data.get("cards", [])

    # Build metrics from cards
    metrics = _build_metrics_from_cards(cards)

    # Build platform section
    platform_section = _build_platform_section()

    # Build activity section
    activity_section = _build_activity_section()

    # Calculate system uptime
    system_uptime = _calculate_system_uptime()

    return {
        "page": {
            "title": "全局概览",
            "description": "系统运行状态与核心指标一览",
            "systemStatus": {
                "label": "系统正常运行",
                "tone": "success",
                "version": "v1.0.0"
            }
        },
        "metrics": metrics,
        "platformSection": platform_section,
        "activitySection": activity_section,
        "sidebar": {
            "unreadMessageCount": 0
        },
        "meta": {
            "refreshIntervalMs": 30000,
            "frozenAt": "P4-L3",
            "schemaVersion": "1.0.0"
        }
    }


def _build_metrics_from_cards(cards: list) -> list:
    """Build metrics array from overview cards."""
    # Map card keys to metric configs
    metric_configs = {
        "read": {
            "id": "published",
            "label": "已发布文章",
            "suffix": "篇",
            "tag": "本月",
            "icon": "document",
            "accent": "purple",
        },
        "engagement": {
            "id": "successRate",
            "label": "发布成功率",
            "suffix": "%",
            "tag": "近7天",
            "icon": "success",
            "accent": "green",
        },
        "fans": {
            "id": "platforms",
            "label": "已接入平台",
            "suffix": "个",
            "tag": "在线",
            "icon": "share",
            "accent": "cyan",
        },
        "revenue": {
            "id": "tasks",
            "label": "待处理任务",
            "suffix": "个",
            "tag": "需要关注",
            "icon": "clock",
            "accent": "orange",
        },
    }

    metrics = []
    for card in cards[:4]:  # Limit to 4 metrics
        key = card.get("key", "")
        config = metric_configs.get(key, metric_configs.get("read"))

        # Extract numeric value from card value (handle K, M suffixes)
        value_str = card.get("value", "0")
        try:
            if "K" in value_str:
                value = str(int(float(value_str.replace("K", "")) * 1000))
            elif "M" in value_str:
                value = str(int(float(value_str.replace("M", "")) * 1000000))
            else:
                value = value_str
        except ValueError:
            value = "0"

        metrics.append({
            "id": config["id"],
            "label": config["label"],
            "value": value,
            "suffix": config["suffix"],
            "tag": config["tag"],
            "icon": config["icon"],
            "accent": config["accent"],
            "trend": {
                "type": _get_trend_type(card.get("trend_direction", "neutral")),
                "label": card.get("detail", "正常")
            }
        })

    return metrics


def _get_trend_type(direction: str) -> str:
    """Map trend direction to overview trend type."""
    mapping = {
        "up": "up",
        "down": "down",
        "neutral": "success",
    }
    return mapping.get(direction, "success")


def _build_platform_section() -> dict:
    """Build platform section data.

    Returns mock platform data for now - should be replaced with
    real account status from accounts module.
    """
    return {
        "title": "平台状态",
        "actionText": "查看全部",
        "items": [
            {
                "id": "wechat",
                "name": "微信公众号",
                "icon": "wechat",
                "accountSummary": "2个账号 · 1个在线",
                "statusLabel": "正常",
                "statusTone": "success",
                "accent": "green",
                "onlineAccounts": 1,
                "totalAccounts": 2,
                "progress": 50,
                "hoverText": "账号状态良好，可正常发布"
            },
            {
                "id": "zhihu",
                "name": "知乎专栏",
                "icon": "zhihu",
                "accountSummary": "1个账号 · 1个在线",
                "statusLabel": "正常",
                "statusTone": "success",
                "accent": "blue",
                "onlineAccounts": 1,
                "totalAccounts": 1,
                "progress": 100,
                "hoverText": None
            },
            {
                "id": "csdn",
                "name": "CSDN",
                "icon": "csdn",
                "accountSummary": "1个账号 · 1个在线",
                "statusLabel": "正常",
                "statusTone": "success",
                "accent": "red",
                "onlineAccounts": 1,
                "totalAccounts": 1,
                "progress": 100
            },
            {
                "id": "juejin",
                "name": "掘金",
                "icon": "juejin",
                "accountSummary": "1个账号 · 0个在线",
                "statusLabel": "离线",
                "statusTone": "muted",
                "accent": "blueLight",
                "onlineAccounts": 0,
                "totalAccounts": 1,
                "progress": 0,
                "hoverText": "授权已过期，请重新登录"
            },
            {
                "id": "xhs",
                "name": "小红书",
                "icon": "xiaohongshu",
                "accountSummary": "1个账号 · 1个在线",
                "statusLabel": "正常",
                "statusTone": "success",
                "accent": "emerald",
                "onlineAccounts": 1,
                "totalAccounts": 1,
                "progress": 100
            }
        ]
    }


def _build_activity_section() -> dict:
    """Build activity section with recent events."""
    return {
        "title": "最近动态",
        "actionText": "查看消息",
        "items": [
            {
                "type": "success",
                "message": "系统初始化完成",
                "timeAgo": "刚刚",
                "messageId": None
            }
        ],
        "systemUptime": {
            "label": "系统运行时间",
            "value": _calculate_system_uptime()
        }
    }


import time

_system_start_time = time.time()


def _calculate_system_uptime() -> str:
    """Calculate system uptime string.

    Returns uptime based on process start time.
    """
    uptime_seconds = int(time.time() - _system_start_time)
    days = uptime_seconds // 86400
    hours = (uptime_seconds % 86400) // 3600
    minutes = (uptime_seconds % 3600) // 60
    return f"{days}天 {hours}小时 {minutes}分钟"
