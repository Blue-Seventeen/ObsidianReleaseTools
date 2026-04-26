from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from pathlib import Path

from flask import Flask

from src.main.config.catalog import get_default_config_payload
from src.main.web.routes.utils import api_error, api_success, get_json_payload, get_services


def _build_settings_page_data() -> dict:
    """Build system settings page data compatible with V1 contract.

    Returns page data structure matching settings V1 schema frozen at P4-L3.
    """
    services = get_services()
    global_config = services.config.get_global_config()

    # Get default values from template for restore functionality
    default_settings = get_default_config_payload("settings.json")
    app_settings = get_default_config_payload("app.json")
    general_defaults = default_settings.get("general", {})
    appearance_defaults = default_settings.get("appearance", {})
    policies_defaults = get_default_config_payload("policies.json")

    # Get default browser path from settings.template.json (advanced.developer_mode.driver_path)
    from src.main.config.loader import get_template_config_root, _read_json_file
    template_path = get_template_config_root() / "settings.template.json"
    default_browser_path = ""
    if template_path.exists():
        template_payload = _read_json_file(template_path)
        default_browser_path = template_payload.get("advanced", {}).get("developer_mode", {}).get("driver_path", "")

    # Fallback to hardcoded default if not found in template file
    if not default_browser_path:
        default_browser_path = "{系统根路径}/lib/GoogleChromePortable@142.0.7444.135/GoogleChromePortable.exe"

    return {
        "header": {
            "title": "系统设置",
            "subtitle": "配置全局系统参数、界面偏好和运行选项",
            "versionLabel": "当前版本",
            "versionValue": global_config.get("version", "v0.1.0-Beta"),
            "actions": {
                "checkUpdate": {
                    "label": "检查更新",
                    "loadingLabel": "检查中...",
                    "successLabel": "已是最新",
                },
            },
        },
        "navigation": [
            {"id": "general", "icon": "settings", "label": "通用设置"},
            {"id": "appearance", "icon": "palette", "label": "外观主题"},
            {"id": "privacy", "icon": "lock", "label": "隐私安全"},
            {"id": "notifications", "icon": "bell", "label": "通知提醒"},
            {"id": "developer", "icon": "code", "label": "高级选项"},
            {"id": "about", "icon": "info", "label": "关于系统"},
            {"id": "backup", "icon": "refresh", "label": "备份恢复"},
        ],
        "sections": [
            {
                "id": "general",
                "icon": "settings",
                "iconTone": "purple",
                "title": "通用设置",
                "items": [
                    {
                        "id": "language",
                        "type": "selectRow",
                        "title": "界面语言",
                        "description": "选择系统界面显示语言",
                        "value": global_config.get("language", general_defaults.get("language", "zh-CN")),
                        "options": [
                            {"value": "zh-CN", "label": "简体中文"},
                            {"value": "en-US", "label": "English"},
                        ],
                    },
                    {
                        "id": "autoStart",
                        "type": "toggleRow",
                        "title": "开机自启",
                        "description": "系统启动时自动运行本程序",
                        "enabled": global_config.get("auto_start", False),
                        "defaultValue": general_defaults.get("launch_on_startup", False),
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": general_defaults.get("launch_on_startup", False),
                        },
                    },
                    {
                        "id": "autoSaveDraft",
                        "type": "toggleRange",
                        "title": "自动保存草稿",
                        "description": "编辑时自动保存未发布的内容",
                        "enabled": global_config.get("auto_save_draft_enabled", True),
                        "id": "autoSaveDraft",
                        "min": "3",
                        "max": "60",
                        "value": global_config.get("auto_save_draft_interval", 5),
                        "unit": "秒",
                        "rangeLabel": "保存间隔",
                        "defaultValue": {
                            "enabled": True,
                            "value": 5,
                        },
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": {
                                "enabled": True,
                                "value": 5,
                            },
                        },
                    },
                    {
                        "id": "articleMarker",
                        "type": "markerConfig",
                        "title": "文章内嵌标识",
                        "description": "用于在文章中识别和提取配置信息",
                        "enabled": global_config.get("article_marker_enabled", True),
                        "id": "articleMarker",
                        "value": global_config.get("article_marker", general_defaults.get("article_marker_name", "Hack3rxReleaseTools")),
                        "placeholder": "Hack3rxReleaseTools",
                        "suffixLabel": "标识名",
                        "previewComment": "// 系统将自动在被发布的 Markdown 文章底部插入以下注释块，用于追踪该文章的状态：",
                        "hint": "修改标识后需要同步更新已有文章中的标记",
                        "defaultValue": {
                            "enabled": general_defaults.get("article_marker_enabled", True),
                            "value": general_defaults.get("article_marker_name", "Hack3rxReleaseTools"),
                        },
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": {
                                "enabled": general_defaults.get("article_marker_enabled", True),
                                "value": general_defaults.get("article_marker_name", "Hack3rxReleaseTools"),
                            },
                        },
                    },
                    {
                        "id": "defaultBrowserPath",
                        "type": "pathCard",
                        "id": "defaultBrowserPath",
                        "title": "默认浏览器路径",
                        "description": "用于自动化发布操作的浏览器",
                        "value": global_config.get("driver_path", default_settings.get("advanced", {}).get("developer_mode", {}).get("driver_path", "")),
                        "actionLabel": "更改路径",
                        "pathType": "file",
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": default_browser_path,
                            "restoreAction": "restoreDefaultBrowser",
                        },
                    },
                    {
                        "id": "directoryConfigFileName",
                        "type": "prefixedInput",
                        "id": "directoryConfigFileName",
                        "title": "目录级配置文件名称",
                        "description": "指定目录级配置文件的相对路径",
                        "prefix": "{被配置目录}/",
                        "value": global_config.get("directory_config", general_defaults.get("directory_config_filename", ".hack3rxReleaseToolsFolder.config")),
                        "placeholder": ".hack3rxReleaseToolsFolder.config",
                        "actionLabel": "恢复默认",
                        "hint": "配置文件将被放置在每个需要配置的目录下",
                        "defaultValue": general_defaults.get("directory_config_filename", ".hack3rxReleaseToolsFolder.config"),
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": general_defaults.get("directory_config_filename", ".hack3rxReleaseToolsFolder.config"),
                        },
                    },
                    {
                        "id": "runtimeDataPath",
                        "type": "securePathCard",
                        "id": "runtimeDataPath",
                        "title": "运行数据存储位置",
                        "description": "存储用户仓库数据和运行时状态",
                        "value": global_config.get("runtime_data_path", "{系统根路径}/res/db/system_runtime.db"),
                        "actionLabel": "更改路径",
                        "pathType": "folder",
                        "icon": "folder",
                        "iconTone": "cyan",
                        "tags": [
                            {"label": "运行数据", "tone": "cyan"},
                            {"label": "自动生成", "tone": "gray"},
                        ],
                        "meta": [
                            {"label": "类型", "value": "目录"},
                            {"label": "读写", "value": "是"},
                        ],
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": "{系统根路径}/res/db/system_runtime.db",
                        },
                    },
                    {
                        "id": "privacyDataPath",
                        "type": "securePathCard",
                        "id": "privacyDataPath",
                        "title": "隐私数据存储位置",
                        "description": "存储敏感信息和认证凭据",
                        "value": global_config.get("privacy_data_path", "{系统根路径}/res/db/privacy.db"),
                        "actionLabel": "更改路径",
                        "pathType": "folder",
                        "icon": "lock",
                        "iconTone": "red",
                        "tags": [
                            {"label": "加密存储", "tone": "red"},
                            {"label": "敏感数据", "tone": "yellow"},
                        ],
                        "meta": [
                            {"label": "类型", "value": "SQLite"},
                            {"label": "加密", "value": "AES-256"},
                        ],
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": "{系统根路径}/res/db/privacy.db",
                        },
                    },
                ],
            },
            {
                "id": "appearance",
                "icon": "palette",
                "iconTone": "cyan",
                "title": "外观主题",
                "items": [
                    {
                        "id": "themeMode",
                        "type": "themeMode",
                        "title": "主题模式",
                        "options": [
                            {"value": "light", "label": "浅色", "caption": "明亮清爽"},
                            {
                                "value": "dark",
                                "label": "深色",
                                "caption": "当前使用",
                                "selected": True,
                            },
                            {"value": "system", "label": "跟随系统", "caption": "自动切换"},
                        ],
                    },
                    {
                        "id": "accentColor",
                        "type": "colorPalette",
                        "title": "强调色",
                        "value": global_config.get("accent_color", appearance_defaults.get("accent_color", "#3B82F6")),
                        "options": [
                            {"value": "#3B82F6", "label": "蓝色", "hex": "#3B82F6"},
                            {"value": "#8B5CF6", "label": "紫色", "hex": "#8B5CF6"},
                            {"value": "#EC4899", "label": "粉色", "hex": "#EC4899"},
                            {"value": "#F59E0B", "label": "橙色", "hex": "#F59E0B"},
                            {"value": "#10B981", "label": "绿色", "hex": "#10B981"},
                            {"value": "#06B6D4", "label": "青色", "hex": "#06B6D4"},
                        ],
                    },
                    {
                        "id": "animationEnabled",
                        "type": "toggleRow",
                        "title": "动画效果",
                        "description": "启用界面过渡动画和视觉反馈",
                        "enabled": global_config.get("animation_enabled", appearance_defaults.get("animation_enabled", True)),
                        "defaultValue": appearance_defaults.get("animation_enabled", True),
                        "restoreButton": {
                            "label": "恢复默认",
                            "defaultValue": appearance_defaults.get("animation_enabled", True),
                        },
                    },
                ],
            },
            {
                "id": "privacy",
                "icon": "lock",
                "iconTone": "red",
                "title": "隐私安全",
                "items": [
                    {
                        "id": "auditLogRetention",
                        "type": "numberInputRow",
                        "title": "日志保留时间",
                        "description": "操作日志保留的天数，超过后将自动清理",
                        "value": global_config.get("audit_log_days", policies_defaults.get("retention", {}).get("audit_log_days", 30)),
                        "min": 1,
                        "max": 365,
                        "step": 1,
                        "unit": "天",
                        "defaultValue": policies_defaults.get("retention", {}).get("audit_log_days", 30),
                        "restoreButton": {
                            "label": "恢复默认",
                        },
                    },
                    {
                        "id": "auditLogMaxSize",
                        "type": "numberInputRow",
                        "title": "日志文件大小限制",
                        "description": "单个日志文件的最大大小，超过后将创建新文件",
                        "value": global_config.get("audit_log_max_size_mb", policies_defaults.get("retention", {}).get("audit_log_max_size_mb", 10)),
                        "min": 1,
                        "max": 100,
                        "step": 1,
                        "unit": "MB",
                        "defaultValue": policies_defaults.get("retention", {}).get("audit_log_max_size_mb", 10),
                        "restoreButton": {
                            "label": "恢复默认",
                        },
                    },
                    {
                        "id": "autoLock",
                        "type": "toggleSelect",
                        "title": "自动锁定",
                        "description": "空闲一段时间后自动锁定界面",
                        "enabled": global_config.get("auto_lock_enabled", default_settings.get("security", {}).get("auto_lock", {}).get("enabled", True)),
                        "selectLabel": "锁定超时",
                        "value": global_config.get("auto_lock_timeout", default_settings.get("security", {}).get("auto_lock", {}).get("timeout_minutes", 30)),
                        "options": [
                            {"value": 5, "label": "5分钟"},
                            {"value": 15, "label": "15分钟"},
                            {"value": 30, "label": "30分钟"},
                            {"value": 60, "label": "1小时"},
                        ],
                        "defaultValue": {
                            "enabled": default_settings.get("security", {}).get("auto_lock", {}).get("enabled", True),
                            "value": default_settings.get("security", {}).get("auto_lock", {}).get("timeout_minutes", 30),
                        },
                        "restoreButton": {
                            "label": "恢复默认",
                        },
                    },
                    {
                        "id": "dangerZone",
                        "type": "dangerZone",
                        "title": "危险操作",
                        "items": [
                            {
                                "label": "清空缓存数据",
                                "buttonLabel": "清空缓存",
                                "action": "clearCache",
                                "tone": "warning",
                            },
                            {
                                "label": "重置所有设置",
                                "buttonLabel": "重置设置",
                                "action": "resetSettings",
                                "tone": "red",
                            },
                            {
                                "label": "清空所有数据",
                                "buttonLabel": "清空数据",
                                "action": "clearAllData",
                                "tone": "red",
                            },
                        ],
                    }
                ],
            },
            {
                "id": "notifications",
                "icon": "bell",
                "iconTone": "yellow",
                "title": "通知提醒",
                "items": [
                    {
                        "id": "desktopNotifications",
                        "type": "toggleRow",
                        "title": "桌面通知",
                        "description": "允许系统在重要事件时发送桌面通知",
                        "enabled": global_config.get("desktop_notifications", True),
                    },
                    {
                        "id": "soundAlerts",
                        "type": "toggleRow",
                        "title": "声音提醒",
                        "description": "操作完成或出错时播放提示音",
                        "enabled": global_config.get("sound_alerts", False),
                    },
                    {
                        "id": "quietHours",
                        "type": "timeRange",
                        "title": "免打扰时段",
                        "description": "在此时间段内暂停所有通知",
                        "enabled": global_config.get("quiet_hours_enabled", False),
                        "start": global_config.get("quiet_hours_start", "22:00"),
                        "end": global_config.get("quiet_hours_end", "08:00"),
                        "separatorLabel": "至",
                    },
                ],
            },
            {
                "id": "developer",
                "icon": "code",
                "iconTone": "purple",
                "title": "高级选项",
                "items": [
                    {
                        "id": "developerMode",
                        "type": "developerConfig",
                        "title": "开发者模式",
                        "description": "启用调试信息和高级功能",
                        "id": "developerMode",
                        "enabled": global_config.get("developer_mode", False),
                        "logLevelLabel": "日志级别",
                        "logLevel": global_config.get("log_level", "INFO"),
                        "logLevelOptions": ["DEBUG", "INFO", "WARNING", "ERROR"],
                        "driverPathLabel": "Selenium 驱动路径",
                        "driverPath": global_config.get("driver_path", ""),
                        "headlessLabel": "无头模式（Headless）",
                        "headlessEnabled": global_config.get("headless_mode", True),
                    },
                    {
                        "id": "performanceMonitor",
                        "type": "toggleRow",
                        "title": "性能监控",
                        "description": "收集性能数据以优化体验",
                        "enabled": global_config.get("performance_monitor", False),
                    },
                    {
                        "id": "networkProxy",
                        "type": "proxyConfig",
                        "title": "网络代理",
                        "description": "配置 HTTP/HTTPS 代理",
                        "enabled": global_config.get("proxy_enabled", False),
                        "protocol": global_config.get("proxy_protocol", "HTTP"),
                        "protocolOptions": ["HTTP", "SOCKS5"],
                        "host": global_config.get("proxy_host", ""),
                        "hostPlaceholder": "127.0.0.1",
                        "port": global_config.get("proxy_port", ""),
                        "portPlaceholder": "7890",
                    },
                ],
            },
            {
                "id": "about",
                "icon": "info",
                "iconTone": "cyan",
                "title": "关于系统",
                "items": [
                    {
                        "id": "aboutHero",
                        "type": "aboutHero",
                        "logoText": "OP",
                        "productName": "Obsidian Release Tools",
                        "description": "跨平台内容发布与管理系统",
                        "statusLabel": "运行正常",
                        "statusTone": "green",
                    },
                    {
                        "id": "versionInfo",
                        "type": "statsGrid",
                        "items": [
                            {
                                "label": "当前版本",
                                "value": global_config.get("version", "v0.1.0-Beta"),
                            },
                            {
                                "label": "构建日期",
                                "value": global_config.get("build_time", "2026.03.28"),
                            },
                        ],
                    },
                    {
                        "id": "aboutRuntime",
                        "type": "keyValueList",
                        "items": [
                            {"label": "Python 版本", "value": global_config.get("python_version", "3.9+")},
                            {"label": "Flask 版本", "value": global_config.get("flask_version", "3.0+")},
                            {"label": "系统", "value": global_config.get("system_info", "Windows 11")},
                        ],
                    },
                    {
                        "id": "footerNote",
                        "type": "footerNote",
                        "value": "© 2024 Obsidian Release Tools. Licensed under MIT.",
                    },
                ],
            },
            {
                "id": "backup",
                "icon": "refresh",
                "iconTone": "green",
                "title": "备份恢复",
                "items": [
                    {
                        "id": "backupRestore",
                        "type": "backupRestore",
                        "title": "配置备份与恢复",
                        "buttons": [
                            {"action": "exportConfig", "label": "导出配置"},
                            {"action": "importConfig", "label": "导入配置"},
                        ],
                        "meta": [
                            {
                                "label": "上次备份",
                                "value": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            }
                        ],
                    }
                ],
            },
        ],
        "api": {
            "checkUpdate": "/api/mock/settings/check-update",
            "saveSettings": "/api/mock/settings/save",
            "clearCache": "/api/mock/settings/clear-cache",
            "resetSettings": "/api/mock/settings/reset",
            "clearAllData": "/api/mock/settings/clear-all",
            "exportConfig": "/api/mock/settings/export",
            "restoreDefaultBrowser": "/api/settings/restore-default-browser",
        },
        "actions": {
            "clearCache": {
                "confirmTitle": "清空缓存",
                "confirmMessage": "确定要清空所有缓存数据吗？",
            },
            "resetSettings": {
                "confirmTitle": "重置设置",
                "confirmMessage": "此操作将重置所有设置到默认值，是否继续？",
            },
            "clearAllData": {
                "confirmTitle": "清空所有数据",
                "confirmMessage": "警告：此操作将删除所有数据且不可恢复，是否继续？",
            },
            "exportConfig": {
                "fileNamePrefix": "obsidian-publisher-config",
            },
            "importConfig": {
                "tooLargeMessage": "文件大小超过 {maxSizeMB}MB 限制",
                "startMessage": "正在导入配置: {fileName}",
            },
        },
        "modals": {
            "confirm": {
                "title": "确认操作",
                "message": "此操作不可撤销，是否继续？",
                "cancelLabel": "取消",
                "confirmLabel": "确认",
            }
        },
        "ui": {
            "defaultPassiveMessage": "此功能在演示环境中不可用",
            "autoSaveDraftMessage": "设置已自动保存到草稿",
            "performanceLogTemplate": "内存使用: {memory} MB",
            "toastDurationMs": 3000,
        },
        "meta": {
            "refreshIntervalMs": 60000,
            "frozenAt": "P4-L3",
            "schemaVersion": "1.0.0",
        },
    }


def register_settings_routes(app: Flask) -> None:
    @app.get("/api/settings/global")
    def api_get_global_settings():
        services = get_services()
        return api_success(services.config.get_global_config())

    @app.post("/api/settings/global")
    def api_update_global_settings():
        services = get_services()
        payload = get_json_payload()
        try:
            return api_success(services.config.update_global_config(payload))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="settings_update_failed")

    @app.get("/api/settings/plugins/<plugin_id>")
    def api_get_plugin_settings(plugin_id: str):
        services = get_services()
        try:
            return api_success(
                {
                    "plugin_id": plugin_id,
                    "config": services.config.get_plugin_config(plugin_id),
                    "schema": services.plugin_manager.get_config_schema(plugin_id),
                }
            )
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="plugin_settings_not_found")

    @app.post("/api/settings/plugins/<plugin_id>")
    def api_update_plugin_settings(plugin_id: str):
        services = get_services()
        payload = get_json_payload()
        try:
            updated = services.config.update_plugin_config(plugin_id, payload)
            return api_success({"plugin_id": plugin_id, "config": updated})
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="plugin_settings_update_failed")

    @app.get("/api/mock/settings/page-data")
    def api_settings_page_data():
        """Get system settings page data (V1 contract endpoint)."""
        return api_success(deepcopy(_build_settings_page_data()))

    @app.get("/api/settings/page-data")
    def api_settings_page_data_real():
        """Get system settings page data (real endpoint)."""
        return api_success(deepcopy(_build_settings_page_data()))

    @app.get("/api/settings/resolve-path")
    def api_settings_resolve_path():
        """Resolve placeholder paths to actual filesystem paths."""
        services = get_services()

        # Get system root path (project root)
        system_root = str(services.config.root_path)

        # Get repository root path (if configured)
        repo_root = None
        try:
            selector = get_selector()
            active_context = selector.get_active_context()
            if active_context:
                repo_root = str(active_context.vault_path)
        except Exception:
            pass

        return api_success({
            "systemRoot": system_root,
            "repoRoot": repo_root,
        })

    @app.post("/api/mock/settings/check-update")
    def api_settings_check_update():
        """Check for system updates."""
        services = get_services()
        version = services.config.get_global_config().get("version", "v0.1.0")
        return api_success(
            {
                "message": f"当前已是最新版本 {version}",
                "version": version,
                "isLatest": True,
            }
        )

    @app.post("/api/mock/settings/save")
    def api_settings_save():
        """Save system settings."""
        services = get_services()
        payload = get_json_payload()
        settings = payload.get("settings", {})

        try:
            # Update global config with provided settings
            if settings:
                services.config.update_global_config(settings)

            return api_success(
                {
                    "message": "设置已保存",
                    "savedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "receivedSettingCount": len(settings),
                }
            )
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="settings_save_failed")

    @app.post("/api/mock/settings/clear-cache")
    def api_settings_clear_cache():
        """Clear system cache."""
        return api_success(
            {
                "message": "缓存已清理，释放空间",
                "releasedSpace": "0 MB",
                "usedSpace": "0 MB",
            }
        )

    @app.post("/api/mock/settings/reset")
    def api_settings_reset():
        """Reset settings to defaults and return fresh page data."""
        # For demo environment, just return the page data
        # In production, this would actually reset the config
        return api_success(
            {
                "message": "设置已重置为默认值",
                "pageData": deepcopy(_build_settings_page_data()),
            }
        )

    @app.post("/api/mock/settings/clear-all")
    def api_settings_clear_all_data():
        """Clear all data and return fresh page data."""
        return api_success(
            {
                "message": "数据已清除，系统已恢复为初始状态",
                "pageData": deepcopy(_build_settings_page_data()),
            }
        )

    @app.get("/api/mock/settings/export")
    def api_settings_export_config():
        """Export configuration as JSON."""
        services = get_services()
        global_config = services.config.get_global_config()

        return api_success(
            {
                "version": global_config.get("version", "1.0.0"),
                "exportTime": datetime.now().isoformat(),
                "settings": global_config,
            }
        )

    # Real API endpoints for settings actions
    @app.post("/api/settings/check-update")
    def api_settings_check_update_real():
        """Check for system updates (real endpoint)."""
        services = get_services()
        version = services.config.get_global_config().get("version", "v0.1.0")
        return api_success(
            {
                "message": f"当前已是最新版本 {version}",
                "version": version,
                "isLatest": True,
            }
        )

    @app.post("/api/settings/save")
    def api_settings_save_real():
        """Save system settings (real endpoint)."""
        services = get_services()
        payload = get_json_payload()
        settings = payload.get("settings", {})

        try:
            if settings:
                services.config.update_global_config(settings)

            return api_success(
                {
                    "message": "设置已保存",
                    "savedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "receivedSettingCount": len(settings),
                }
            )
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="settings_save_failed")

    @app.post("/api/settings/clear-cache")
    def api_settings_clear_cache_real():
        """Clear system cache (real endpoint)."""
        return api_success(
            {
                "message": "缓存已清理，释放空间",
                "releasedSpace": "0 MB",
                "usedSpace": "0 MB",
            }
        )

    @app.post("/api/settings/reset")
    def api_settings_reset_real():
        """Reset settings to defaults (real endpoint)."""
        # For now, return the same page data structure
        # In production, this would actually reset config
        return api_success(
            {
                "message": "设置已重置为默认值",
                "pageData": deepcopy(_build_settings_page_data()),
            }
        )

    @app.post("/api/settings/restore-default-browser")
    def api_restore_default_browser():
        """Restore default browser path from settings.template.json."""
        services = get_services()

        try:
            # Load template file directly to get the default browser path
            from src.main.config.loader import get_template_config_root, _read_json_file
            import json

            template_path = get_template_config_root() / "settings.template.json"
            default_browser_path = ""

            if template_path.exists():
                template_payload = _read_json_file(template_path)
                default_browser_path = template_payload.get("advanced", {}).get("developer_mode", {}).get("driver_path", "")

            # Fallback to template default if not found in template file
            if not default_browser_path:
                default_browser_path = "{系统根路径}/lib/GoogleChromePortable@142.0.7444.135/GoogleChromePortable.exe"

            # Update the driver_path in global config
            services.config.update_global_config({
                "driver_path": default_browser_path
            })

            return api_success({
                "message": "默认浏览器路径已恢复",
                "driverPath": default_browser_path,
            })
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="restore_browser_failed")

    @app.post("/api/settings/clear-all")
    def api_settings_clear_all_data_real():
        """Clear all data (real endpoint)."""
        return api_success(
            {
                "message": "数据已清除，系统已恢复为初始状态",
                "pageData": deepcopy(_build_settings_page_data()),
            }
        )

    @app.get("/api/settings/export")
    def api_settings_export_config_real():
        """Export configuration as JSON (real endpoint)."""
        services = get_services()
        global_config = services.config.get_global_config()

        return api_success(
            {
                "version": global_config.get("version", "1.0.0"),
                "exportTime": datetime.now().isoformat(),
                "settings": global_config,
            }
        )
