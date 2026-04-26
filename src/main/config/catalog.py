from __future__ import annotations

from copy import deepcopy
from typing import Any


def _wechat_platform() -> dict[str, Any]:
    return {
        "platform_id": "wechat_official_account",
        "plugin_id": "plugin-mp.weixin.qq.com",
        "display_name": "微信公众号",
        "short_name": "公众号",
        "aliases": ["微信", "公众号", "wechat", "mp"],
        "badge_text": "微",
        "icon_key": "wechat",
        "accent": "#22C55E",
        "badge_tone": "green",
        "load_bar_start_tone": "green",
        "load_bar_end_tone": "emerald",
        "sort_order": 10,
        "enabled": True,
        "capabilities": ["login", "draft", "publish", "analytics", "comments"],
        "login_methods": ["qrcode", "password", "api"],
        "supported_resource_formats": ["rich_text", "article", "image", "attachment"],
    }


def _zhihu_platform() -> dict[str, Any]:
    return {
        "platform_id": "zhihu",
        "plugin_id": "plugin-zhihu.com",
        "display_name": "知乎",
        "short_name": "知乎",
        "aliases": ["知乎", "zhihu"],
        "badge_text": "知",
        "icon_key": "zhihu",
        "accent": "#3B82F6",
        "badge_tone": "blue",
        "load_bar_start_tone": "blue",
        "load_bar_end_tone": "indigo",
        "sort_order": 20,
        "enabled": True,
        "capabilities": ["login", "draft", "publish", "analytics"],
        "login_methods": ["password", "api"],
        "supported_resource_formats": ["article", "image"],
    }


DEFAULT_CONFIG_PAYLOADS: dict[str, dict[str, Any]] = {
    "app.json": {
        "schema_version": 1,
        "app": {
            "name": "Obsidian Release Tools",
            "display_name": "Obsidian Release Tools",
            "locale": "zh-CN",
            "timezone": "Asia/Shanghai",
        },
        "storage": {
            "config_root": "./res/config",
            "template_config_root": "./res/template_config",
            "privacy_db_path": "./res/db/privacy.db",
            "system_runtime_db_path": "./res/db/system_runtime.db",
            "platform_draft_vault_path": "./res/vaults/platform_drafts",
            "resource_runtime_dirname": ".hack3rxPublisher",
            "runtime_db_filename": "runtime.db",
            "plugin_scan_path": "./plugins",
            "default_browser_path": "",
            "vault_path": "",
            "attachment_path": "",
        },
        "security": {
            "encryption_enabled": True,
            "encryption_scheme": "AES-256-GCM",
            "secret_key_provider": "os_keyring",
        },
    },
    "ui.json": {
        "schema_version": 1,
        "navigation": {
            "primary": [
                "overview",
                "articles",
                "accounts",
                "publish",
                "analytics",
                "plugins",
                "messages",
                "settings",
            ]
        },
        "pagination": {
            "default_page_size": 20,
            "page_size_options": [10, 20, 50, 100],
        },
        "pages": {
            "overview": {
                "title": "全局概览",
                "subtitle": "实时监控跨平台内容发布状态",
                "refresh_interval_seconds": 30,
            },
            "articles": {
                "title": "资源仓库",
                "subtitle": "管理当前资源仓库中的文章、目录规则与发布状态",
            },
            "accounts": {
                "title": "账号管理",
                "subtitle": "统一管理平台账号、凭证与默认账号",
                "page_size": 5,
                "search_placeholder": "搜索账号、作者名、平台别名...",
            },
            "publish": {
                "title": "任务队列",
                "subtitle": "查看发布任务、分发状态与执行日志",
            },
            "analytics": {
                "title": "数据分析",
                "subtitle": "查看当前资源仓库的表现与平台数据",
            },
            "plugins": {
                "title": "插件管理",
                "subtitle": "管理插件、市场快照与升级状态",
            },
            "messages": {
                "title": "消息中心",
                "subtitle": "查看系统通知、任务状态及异常告警",
            },
            "settings": {
                "title": "系统设置",
                "subtitle": "维护系统级参数、通知与安全策略",
            },
        },
        "display": {
            "task_statuses": {
                "queued": {"label": "排队中", "tone": "gray"},
                "running": {"label": "执行中", "tone": "blue"},
                "success": {"label": "成功", "tone": "green"},
                "failed": {"label": "失败", "tone": "red"},
                "cancelled": {"label": "已取消", "tone": "yellow"},
            },
            "message_levels": {
                "info": {"label": "信息", "tone": "blue"},
                "warning": {"label": "警告", "tone": "yellow"},
                "error": {"label": "错误", "tone": "red"},
                "critical": {"label": "严重", "tone": "red"},
            },
            "message_categories": {
                "publish_success": {"label": "发布成功", "tone": "green", "icon_key": "check-circle"},
                "publish_error": {"label": "发布失败", "tone": "red", "icon_key": "x-circle"},
                "auth_required": {"label": "需要扫码", "tone": "blue", "icon_key": "qr-code"},
                "quota_warning": {"label": "配额预警", "tone": "yellow", "icon_key": "alert-triangle"},
                "sync_conflict": {"label": "同步冲突", "tone": "orange", "icon_key": "git-merge"},
                "plugin_error": {"label": "插件异常", "tone": "red", "icon_key": "plug-zap"},
            },
            "quota_statuses": {
                "healthy": {"label": "正常", "tone": "green"},
                "warning": {"label": "预警", "tone": "yellow"},
                "exhausted": {"label": "耗尽", "tone": "red"},
                "expired": {"label": "过期", "tone": "gray"},
            },
        },
    },
    "platforms.json": {
        "schema_version": 1,
        "platforms": [
            _wechat_platform(),
            _zhihu_platform(),
        ],
    },
    "analytics.json": {
        "schema_version": 1,
        "meta": {
            "periods": [
                {"key": "today", "label": "今日"},
                {"key": "week", "label": "本周"},
                {"key": "month", "label": "本月"},
                {"key": "year", "label": "全年"},
                {"key": "all", "label": "全部"},
            ],
            "metrics": [
                {"key": "read", "label": "阅读"},
                {"key": "publish", "label": "发布量"},
                {"key": "engagement", "label": "互动转化率"},
                {"key": "fans", "label": "粉丝变化"},
                {"key": "revenue", "label": "收益"},
            ],
            "ranking_metrics": [
                {"key": "read", "label": "按阅读排序"},
                {"key": "engagement", "label": "按互动排序"},
                {"key": "revenue", "label": "按收益排序"},
            ],
        },
        "tag_analysis": {
            "top_n": 30,
            "snapshot_granularity": "day",
        },
    },
    "plugins.json": {
        "schema_version": 1,
        "market": {
            "enabled": True,
            "sources": [
                {
                    "source_id": "official",
                    "name": "官方插件源",
                    "url": "https://plugins.example.com/index.json",
                    "priority": 1,
                }
            ],
            "check_update_on_startup": True,
            "check_interval_hours": 12,
            "local_install_max_mb": 200,
            "allow_git_install": True,
        },
        "defaults": {
            "request_timeout_seconds": 30,
            "max_parallel_tasks": 3,
            "auto_enable_after_install": False,
        },
        "plugins": {},
    },
    "policies.json": {
        "schema_version": 1,
        "queue": {
            "max_concurrency": 5,
            "default_retry_count": 3,
            "paused_on_startup": False,
            "task_retention_days": 30,
        },
        "publish": {
            "default_mode": "draft",
            "allow_direct_publish": True,
            "asset_deduplicate_enabled": True,
            "content_hash_strategy": "md5",
        },
        "messages": {
            "auto_refresh_enabled": True,
            "auto_refresh_interval_seconds": 30,
            "badge_unread_cap": 99,
            "retention_days": 30,
        },
        "analytics": {
            "default_period": "30d",
            "snapshot_granularity": "day",
            "top_n": 5,
            "aggregate_at": "02:00",
        },
        "notifications": {
            "desktop_enabled": True,
            "email_enabled": False,
            "webhook_enabled": False,
            "quiet_hours": {
                "enabled": False,
                "start": "23:00",
                "end": "08:00",
            },
        },
        "retention": {
            "plugin_market_cache_days": 7,
            "analytics_snapshot_days": 365,
            "message_days": 30,
            "task_log_days": 90,
            "audit_log_days": 30,
            "audit_log_max_size_mb": 10,
        },
    },
    "resource_repository.json": {
        "schema_version": 1,
        "repository": {
            "default_open_directory": "{系统根路径}/res/cache/drafts/",
            "asset_directory": "{系统根路径}/res/cache/drafts/attachedResources",
            "auto_sync_enabled": False,
            "passive_sync_interval_seconds": 60,
        },
        "virtual_folders": {
            "items": [
                {
                    "key": "drafts",
                    "name": "草稿箱",
                    "icon": "draft",
                    "query_rule": "status in ('draft', 'unpublished')",
                    "count": 0,
                    "badge": "平台",
                },
                {
                    "key": "published",
                    "name": "已发布",
                    "icon": "check",
                    "query_rule": "status = 'published'",
                    "count": 0,
                },
                {
                    "key": "deleted",
                    "name": "已删除",
                    "icon": "trash",
                    "query_rule": "status = 'deleted'",
                    "count": 0,
                },
            ]
        },
        "folder_categories": {
            "options": [
                {"code": "frontend", "label": "前端开发"},
                {"code": "backend", "label": "后端架构"},
                {"code": "automation", "label": "自动化工作流"},
                {"code": "notes", "label": "学习笔记"},
                {"code": "life", "label": "生活随笔"},
            ]
        },
        "preview": {
            "open_on_eye_click": True,
            "max_preview_lines": 80,
            "show_word_count": True,
            "show_reading_time": True,
            "code_syntax_highlight": True,
        },
        "file_list": {
            "default_sort_by": "updated_at",
            "default_sort_order": "desc",
            "show_hidden_files": False,
        },
        "tag_management": {
            "enable_auto_tagging": False,
            "max_suggested_tags": 5,
        },
    },
    "settings.json": {
        "schema_version": 1,
        "general": {
            "article_marker_enabled": True,
            "article_marker_name": "Hack3rxReleaseTools",
            "directory_config_filename": ".hack3rxReleaseToolsFolder.config",
            "directory_config_file_hide": True,
            "language": "zh-CN",
            "launch_on_startup": False,
        },
        "storage": {
            "secrets_path": "./res/db/privacy.db",
        },
        "security": {
            "access_password": {
                "enabled": False,
            },
            "auto_lock": {
                "enabled": True,
                "timeout_minutes": 30,
            },
        },
        "editor": {
            "auto_save_enabled": True,
            "auto_save_interval_minutes": 5,
        },
        "appearance": {
            "theme_mode": "dark",
            "accent_color": "#3B82F6",
            "interface_scale_percent": 100,
            "animation_enabled": True,
        },
        "notifications": {
            "desktop": {
                "enabled": True,
            },
            "email": {
                "enabled": False,
                "address": "",
                "scenes": ["daily_summary", "publish_failed", "quota_warning"],
            },
            "webhook": {
                "enabled": False,
            },
        },
        "advanced": {
            "developer_mode": {
                "enabled": False,
                "log_level": "INFO",
                "driver_path": "",
                "headless_enabled": False,
            },
            "network_proxy": {
                "enabled": False,
                "protocol": "http",
                "host": "",
                "port": 0,
            },
            "performance_monitor": {
                "enabled": True,
            },
        },
    },
    "quota.json": {
        "schema_version": 1,
        "defaults": {
            "quota_limit_enabled": True,
            "daily_limit": 0,
            "weekly_limit": 0,
            "monthly_limit": 0,
            "default_validity_days": 7,
        },
        "warning_rules": {
            "time_expiry_days": 7,
            "time_usage_percent": 80,
            "balance_remaining_count": 20,
            "balance_usage_percent": 80,
        },
        "strategies": {
            "allocation_enabled": True,
            "load_balance_enabled": True,
            "auto_migrate_on_expire": False,
        },
        "plan_catalog": {
            "renew_time_options": [
                {"code": "time_7", "label": "7 天", "price": 29.9, "quota_value": 7},
                {"code": "time_30", "label": "30 天", "price": 99.9, "quota_value": 30},
            ],
            "recharge_balance_options": [
                {"code": "balance_50", "label": "50 篇", "price": 19.9, "quota_value": 50},
                {"code": "balance_200", "label": "200 篇", "price": 69.9, "quota_value": 200},
            ],
        },
    },
    "messages.json": {
        "schema_version": 1,
        "page": {
            "title": "消息中心",
            "subtitle": "查看系统通知、任务状态及异常告警",
            "list_title": "消息列表",
            "mark_all_read_label": "全部已读",
            "clear_all_label": "清空消息",
            "unread_suffix": "条未读",
            "auto_refresh_label": "自动刷新",
            "empty_text": "暂无消息",
        },
        "refresh": {
            "interval_seconds": 10,
            "auto_refresh_enabled": True,
            "pause_on_idle_seconds": 50,
        },
        "filters": {
            "default_value": "all",
            "items": [
                {"value": "all", "label": "全部消息"},
                {"value": "unread", "label": "未读消息"},
                {"value": "success", "label": "发布成功"},
                {"value": "error", "label": "发布失败"},
                {"value": "auth", "label": "需要扫码"},
                {"value": "system", "label": "系统通知"}
            ],
        },
        "interaction": {
            "loading_text": "消息数据加载中...",
            "clear_confirm": "确定要清空所有消息吗？此操作不可恢复。",
            "delete_confirm": "确定要删除这条消息吗？",
        },
        "retention": {
            "auto_delete_days": 7,
            "keep_error_messages": True,
        },
    },
}


FILE_DESCRIPTIONS = {
    "app.json": "应用基础配置模板，用于初始化 app.json。",
    "ui.json": "UI 元配置模板，用于初始化页面标题、导航和显示字典。",
    "platforms.json": "平台注册模板，用于初始化平台显示信息与能力边界。",
    "analytics.json": "数据分析默认维度模板。",
    "plugins.json": "插件市场与插件非敏感设置模板。",
    "policies.json": "系统策略模板，用于初始化通知、保留与队列策略。",
    "resource_repository.json": "资源仓库系统级展示与预览配置模板。",
    "settings.json": "系统设置页当前值型配置模板。",
    "quota.json": "配额管理静态模板与默认阈值模板。",
    "messages.json": "消息中心配置模板，包含页面显示、刷新策略和消息保留规则。",
}


FIELD_DESCRIPTION_OVERRIDES = {
    "app.json:app.name": "应用内部名称，用于日志、服务名和构建标识。",
    "app.json:storage.privacy_db_path": "隐私数据库路径。",
    "app.json:storage.system_runtime_db_path": "平台级系统运行库路径，固定归属 system_runtime.db。",
    "app.json:storage.platform_draft_vault_path": "平台内置草稿箱仓库路径；未选择用户仓库时作为默认开发运行库。",
    "app.json:storage.plugin_scan_path": "插件扫描目录。",
    "settings.json:general.article_marker_name": "文章内嵌标识名。",
    "settings.json:general.article_marker_enabled": "是否启用文章内嵌标识。",
    "settings.json:advanced.network_proxy.port": "网络代理端口。",
    "policies.json:retention.audit_log_days": "系统审计日志保留天数。",
    "plugins.json:plugins": "已安装插件的非敏感配置集合。",
}


def infer_field_type(value: Any) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "any"


def _iter_leaf_fields(payload: dict[str, Any], *, prefix: str = "") -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    for key, value in payload.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            fields.extend(_iter_leaf_fields(value, prefix=path))
            continue
        fields.append(
            {
                "path": path,
                "type": infer_field_type(value),
                "required": True,
                "default": deepcopy(value),
                "description": "",
                "init_only": False,
            }
        )
    return fields


def build_template_payload(target_file: str) -> dict[str, Any]:
    """Build template payload for the specified config file.

    For settings.json, returns the new nested format with __own_* metadata fields.
    For other files, returns the old field-list format for backward compatibility.
    """
    defaults = deepcopy(DEFAULT_CONFIG_PAYLOADS[target_file])

    # Special handling for settings.json - use new nested format with __own_* fields
    if target_file == "settings.json":
        # The new format is already defined in the template file
        # Return the defaults directly - template file should be manually maintained
        return defaults

    # For other files, use old field-list format
    fields = _iter_leaf_fields(defaults)
    for field in fields:
        override_key = f"{target_file}:{field['path']}"
        field["description"] = FIELD_DESCRIPTION_OVERRIDES.get(
            override_key,
            f"{target_file} 的 `{field['path']}` 默认值。",
        )
    return {
        "template_version": 1,
        "target_file": target_file,
        "description": FILE_DESCRIPTIONS[target_file],
        "init_policy": "bootstrap_if_missing",
        "fields": fields,
    }


def get_default_config_payload(file_name: str) -> dict[str, Any]:
    return deepcopy(DEFAULT_CONFIG_PAYLOADS[file_name])


def get_template_payload(file_name: str) -> dict[str, Any]:
    return build_template_payload(file_name)


def get_supported_config_files() -> list[str]:
    return list(DEFAULT_CONFIG_PAYLOADS.keys())
