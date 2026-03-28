from __future__ import annotations

from copy import deepcopy
from datetime import datetime

from flask import jsonify, request


API_CONFIG = {
    "pageData": "/api/mock/settings/page-data",
    "checkUpdate": "/api/mock/settings/check-update",
    "saveSettings": "/api/mock/settings/save",
    "clearCache": "/api/mock/settings/clear-cache",
    "resetSettings": "/api/mock/settings/reset",
    "clearAllData": "/api/mock/settings/clear-all-data",
    "exportConfig": "/api/mock/settings/export-config",
}


UI_CONFIG = {
    "loadingText": "正在加载系统设置...",
    "errorTitle": "系统设置加载失败",
    "errorDescription": "伪后端数据暂时不可用，请稍后重试。",
    "retryLabel": "重新加载",
    "toastDurationMs": 3000,
    "defaultPassiveMessage": "这是演示按钮，当前仅用于前端联调展示。",
    "autoSaveDraftMessage": "设置已自动保存到草稿",
    "performanceLogTemplate": "内存使用: {memory} MB",
}


HEADER_CONFIG = {
    "title": "系统设置",
    "subtitle": "管理全局配置，自定义系统行为",
    "versionLabel": "当前版本",
    "versionValue": "v0.1.0-Beta",
    "actions": {
        "checkUpdate": {
            "label": "检查更新",
            "loadingLabel": "检查中...",
            "successLabel": "已是最新",
        },
        "saveSettings": {
            "label": "保存更改",
            "loadingLabel": "保存中...",
            "successLabel": "已保存",
        },
    },
}


NAVIGATION = [
    {"id": "general", "label": "通用设置", "icon": "settings"},
    {"id": "appearance", "label": "外观主题", "icon": "palette"},
    {"id": "notifications", "label": "通知管理", "icon": "bell"},
    {"id": "security", "label": "安全隐私", "icon": "shield"},
    {"id": "advanced", "label": "高级选项", "icon": "settings"},
    {"id": "about", "label": "关于系统", "icon": "info"},
]


GENERAL_SECTION = {
    "id": "general",
    "title": "通用设置",
    "icon": "settings",
    "iconTone": "purple",
    "items": [
        {
            "id": "articleMarker",
            "type": "markerConfig",
            "title": "文章内嵌标识",
            "description": "用于追踪文章变化的 Markdown 注释标识",
            "enabled": True,
            "value": "Hack3rXPublisher",
            "placeholder": "输入标识名称",
            "suffixLabel": "标识名",
            "previewComment": "// 系统将自动在 Markdown 中插入以下注释块：",
            "hint": "此标识用于检测文章内容是否被外部修改，确保发布同步的准确性。",
        },
        {
            "id": "directoryConfigFilename",
            "type": "prefixedInput",
            "title": "目录配置文件名称",
            "description": "用于存储目录级配置的文件名",
            "actionLabel": "恢复默认",
            "prefix": ".",
            "value": "hack3rXPublisher",
            "defaultValue": "hack3rXPublisher",
            "placeholder": "hack3rXPublisher",
            "hint": "该文件将存储在仓库根目录，用于覆盖全局设置的目录特定配置。",
        },
        {
            "id": "language",
            "type": "selectRow",
            "title": "系统语言",
            "description": "选择界面显示语言",
            "value": "zh-CN",
            "options": [
                {"value": "zh-CN", "label": "简体中文"},
                {"value": "zh-TW", "label": "繁體中文"},
                {"value": "en-US", "label": "English"},
                {"value": "ja-JP", "label": "日本語"},
            ],
        },
        {
            "id": "launchOnStartup",
            "type": "toggleRow",
            "title": "开机自启",
            "description": "系统启动时自动运行 Obsidian Publisher",
            "enabled": True,
        },
        {
            "id": "defaultBrowserPath",
            "type": "codeActionRow",
            "title": "默认浏览器路径",
            "description": "用于自动化发布操作的浏览器",
            "value": "/usr/bin/google-chrome",
            "actionLabel": "更改",
            "actionMessage": "这里可以接入系统文件选择器，用于挑选浏览器可执行文件。",
        },
        {
            "id": "autoSaveDraft",
            "type": "toggleRange",
            "title": "自动保存草稿",
            "description": "编辑内容时自动保存到本地",
            "enabled": True,
            "rangeLabel": "保存间隔",
            "min": 1,
            "max": 10,
            "value": 3,
            "unit": "分钟",
        },
        {
            "id": "runtimeStoragePath",
            "type": "pathCard",
            "title": "运行数据存储位置",
            "description": "存储用户仓库数据，该位置是相对于用户仓库路径而言的",
            "actionLabel": "更改路径",
            "actionMessage": "这里可以接入目录选择器，用于修改运行数据目录。",
            "value": "/home/user/.config/obsidian-publisher/data",
            "stats": [
                {"key": "usedSpace", "label": "已用空间", "value": "234 MB"},
            ],
            "inlineAction": {
                "action": "clearCache",
                "label": "清理缓存",
                "tone": "red",
            },
        },
        {
            "id": "secretStoragePath",
            "type": "securePathCard",
            "title": "隐私数据存储位置",
            "description": "存储用户的账号密码等敏感信息，该设置是相对于系统路径而言的",
            "icon": "lock",
            "iconTone": "purple",
            "actionLabel": "更改路径",
            "actionMessage": "这里可以接入安全存储目录选择器，用于修改密钥与凭证存放位置。",
            "value": "/home/user/.config/obsidian-publisher/secrets",
            "tags": [
                {"label": "AES-256 加密", "tone": "green"},
            ],
            "meta": [
                {"label": "上次备份", "value": "2 天前"},
            ],
        },
    ],
}


APPEARANCE_SECTION = {
    "id": "appearance",
    "title": "外观主题",
    "icon": "palette",
    "iconTone": "cyan",
    "items": [
        {
            "id": "themeMode",
            "type": "themeMode",
            "title": "主题模式",
            "selectedCaption": "当前使用",
            "options": [
                {
                    "value": "dark",
                    "label": "深色模式",
                    "caption": "当前使用",
                    "selected": True,
                    "icon": "moon",
                },
                {
                    "value": "light",
                    "label": "浅色模式",
                    "caption": "",
                    "selected": False,
                    "icon": "sun",
                },
                {
                    "value": "system",
                    "label": "跟随系统",
                    "caption": "",
                    "selected": False,
                    "icon": "clock",
                },
            ],
        },
        {
            "id": "accentColor",
            "type": "colorPalette",
            "title": "强调色",
            "value": "purple",
            "options": [
                {"value": "purple", "label": "紫色", "hex": "#8b5cf6"},
                {"value": "cyan", "label": "青色", "hex": "#06b6d4"},
                {"value": "pink", "label": "粉色", "hex": "#ec4899"},
                {"value": "green", "label": "绿色", "hex": "#10b981"},
                {"value": "orange", "label": "橙色", "hex": "#f97316"},
                {"value": "red", "label": "红色", "hex": "#ef4444"},
            ],
        },
        {
            "id": "interfaceScale",
            "type": "scaleSlider",
            "title": "界面缩放",
            "min": 80,
            "max": 150,
            "value": 100,
            "unit": "%",
            "markers": ["80%", "100%", "150%"],
        },
        {
            "id": "animationEffects",
            "type": "toggleRow",
            "title": "动画效果",
            "description": "启用界面过渡动画",
            "enabled": True,
        },
    ],
}


NOTIFICATIONS_SECTION = {
    "id": "notifications",
    "title": "通知管理",
    "icon": "bell",
    "iconTone": "yellow",
    "items": [
        {
            "id": "desktopNotifications",
            "type": "toggleRow",
            "title": "桌面通知",
            "description": "发布完成或失败时显示系统通知",
            "enabled": True,
        },
        {
            "id": "emailNotifications",
            "type": "emailConfig",
            "title": "邮件通知",
            "description": "接收每日发布报告和异常提醒",
            "enabled": True,
            "email": "user@example.com",
            "checks": [
                {"id": "dailySummary", "label": "每日摘要", "checked": True},
                {"id": "publishFailed", "label": "发布失败", "checked": True},
                {"id": "quotaWarning", "label": "配额预警", "checked": False},
            ],
        },
        {
            "id": "webhookNotifications",
            "type": "webhookConfig",
            "title": "Webhook 通知",
            "description": "推送事件到自定义接口（如飞书、钉钉）",
            "enabled": False,
            "value": "",
            "placeholder": "https://open.feishu.cn/open-apis/bot/v2/hook/...",
        },
        {
            "id": "quietHours",
            "type": "timeRange",
            "title": "免打扰时段",
            "description": "设置不发送通知的时间段",
            "enabled": False,
            "start": "22:00",
            "end": "08:00",
            "separatorLabel": "至",
        },
    ],
}


SECURITY_SECTION = {
    "id": "security",
    "title": "安全隐私",
    "icon": "shield",
    "iconTone": "green",
    "items": [
        {
            "id": "accessPassword",
            "type": "passwordConfig",
            "title": "访问密码",
            "description": "启动系统时需要输入密码",
            "enabled": False,
            "passwordPlaceholder": "设置密码",
            "confirmPlaceholder": "确认密码",
        },
        {
            "id": "dataEncryption",
            "type": "toggleStatusRow",
            "title": "敏感数据加密",
            "description": "使用 AES-256 加密存储账号凭证",
            "enabled": True,
            "statusLabel": "已启用",
            "statusTone": "green",
        },
        {
            "id": "autoLock",
            "type": "toggleSelect",
            "title": "自动锁定",
            "description": "空闲一段时间后自动锁定界面",
            "enabled": True,
            "selectLabel": "锁定时间",
            "value": "15m",
            "options": [
                {"value": "5m", "label": "5 分钟"},
                {"value": "15m", "label": "15 分钟"},
                {"value": "30m", "label": "30 分钟"},
                {"value": "1h", "label": "1 小时"},
            ],
        },
        {
            "id": "operationLogs",
            "type": "actionInfo",
            "title": "操作日志",
            "description": "记录所有敏感操作以便审计",
            "actionLabel": "查看日志",
            "actionMessage": "这里可以接入日志抽屉或日志详情页。",
            "info": [
                {"label": "日志保留", "value": "30 天"},
                {"label": "最后记录", "value": "2 分钟前"},
            ],
        },
        {
            "id": "dangerZone",
            "type": "dangerZone",
            "title": "危险区域",
            "items": [
                {
                    "action": "clearAllData",
                    "label": "清除所有数据",
                    "buttonLabel": "清除数据",
                    "tone": "red",
                },
                {
                    "action": "resetSettings",
                    "label": "重置系统设置",
                    "buttonLabel": "重置",
                    "tone": "default",
                },
            ],
        },
    ],
}


ADVANCED_SECTION = {
    "id": "advanced",
    "title": "高级选项",
    "icon": "settings",
    "iconTone": "orange",
    "items": [
        {
            "id": "developerMode",
            "type": "developerConfig",
            "title": "开发者模式",
            "description": "启用调试信息和高级功能",
            "enabled": False,
            "panelTitle": "开发者选项",
            "logLevelLabel": "日志级别",
            "logLevel": "INFO",
            "logLevelOptions": ["ERROR", "WARNING", "INFO", "DEBUG", "VERBOSE"],
            "driverPathLabel": "Selenium 驱动路径",
            "driverPath": "/usr/local/bin/chromedriver",
            "headlessLabel": "无头模式（Headless）",
            "headlessEnabled": True,
        },
        {
            "id": "networkProxy",
            "type": "proxyConfig",
            "title": "网络代理",
            "description": "配置 HTTP/HTTPS 代理",
            "enabled": False,
            "protocol": "HTTP",
            "protocolOptions": ["HTTP", "SOCKS5"],
            "host": "",
            "hostPlaceholder": "127.0.0.1",
            "port": "",
            "portPlaceholder": "7890",
        },
        {
            "id": "backupRestore",
            "type": "backupRestore",
            "title": "备份与恢复",
            "buttons": [
                {"action": "exportConfig", "label": "导出配置"},
                {"action": "importConfig", "label": "导入配置"},
            ],
            "meta": [
                {"label": "上次备份", "value": "3 天前"},
                {"label": "文件大小", "value": "12.5 MB"},
            ],
            "importAccept": ".json,.zip",
            "importMaxSizeMB": 10,
        },
        {
            "id": "performanceMonitor",
            "type": "toggleRow",
            "title": "性能监控",
            "description": "收集性能数据以优化体验",
            "enabled": True,
        },
    ],
}


ABOUT_SECTION = {
    "id": "about",
    "title": "关于系统",
    "icon": "info",
    "iconTone": "gray",
    "items": [
        {
            "id": "aboutHero",
            "type": "aboutHero",
            "logoText": "Op",
            "productName": "Obsidian Publisher",
            "description": "跨平台内容发布管理系统",
            "statusLabel": "运行正常",
            "statusTone": "green",
        },
        {
            "id": "aboutStats",
            "type": "statsGrid",
            "items": [
                {"value": "v0.1.0-Beta", "label": "当前版本"},
                {"value": "2026.03.28", "label": "构建日期"},
            ],
        },
        {
            "id": "aboutRuntime",
            "type": "keyValueList",
            "items": [
                {"label": "Python", "value" : "v3.9.6"},
                # {"label": "Electron", "value": "v28.0.0"},
                # {"label": "Node.js", "value": "v18.19.0"},
                {"label": "GoogleChromePortable", "value": "v142.0.7444.135"},
                {"label": "系统", "value": "Microsoft Windows 11 家庭中文版"},
            ],
        },
        {
            "id": "aboutLinks",
            "type": "linkButtons",
            "items": [
                {
                    "label": "使用文档",
                    "href": "#",
                    "message": "文档链接可在后端替换为正式地址。",
                },
                {
                    "label": "反馈问题",
                    "href": "#",
                    "message": "反馈入口可在后端替换为工单或 issue 地址。",
                },
                {
                    "label": "GitHub",
                    "href": "#",
                    "message": "GitHub 地址可在后端替换为正式仓库链接。",
                },
            ],
        },
        {
            "id": "aboutCopyright",
            "type": "footerNote",
            "value": "© 2024 Obsidian Publisher. Licensed under MIT.",
        },
    ],
}


MODALS_CONFIG = {
    "confirm": {
        "title": "确认操作",
        "message": "此操作不可撤销，是否继续？",
        "cancelLabel": "取消",
        "confirmLabel": "确认",
    }
}


ACTIONS_CONFIG = {
    "clearCache": {
        "confirmTitle": "清理缓存数据",
        "confirmMessage": "将清理临时文件、日志缓存和未使用的资源文件，此操作不可撤销。",
    },
    "clearAllData": {
        "confirmTitle": "清除所有数据",
        "confirmMessage": "此操作将删除所有账号配置、发布历史和系统设置，数据不可恢复。是否继续？",
    },
    "resetSettings": {
        "confirmTitle": "重置系统设置",
        "confirmMessage": "此操作将恢复所有设置为默认值，但不会删除账号数据。是否继续？",
    },
    "exportConfig": {
        "fileNamePrefix": "obsidian-publisher-config",
    },
    "importConfig": {
        "startMessage": "正在导入配置: {fileName}",
        "tooLargeMessage": "文件大小超过 {maxSizeMB}MB 限制",
    },
}


SECTIONS = [
    GENERAL_SECTION,
    APPEARANCE_SECTION,
    NOTIFICATIONS_SECTION,
    SECURITY_SECTION,
    ADVANCED_SECTION,
    ABOUT_SECTION,
]


def _build_system_settings_page_data() -> dict:
    """系统设置页的整页 mock 数据。"""

    return {
        "api": deepcopy(API_CONFIG),
        "ui": deepcopy(UI_CONFIG),
        "header": deepcopy(HEADER_CONFIG),
        "navigation": deepcopy(NAVIGATION),
        "sections": deepcopy(SECTIONS),
        "modals": deepcopy(MODALS_CONFIG),
        "actions": deepcopy(ACTIONS_CONFIG),
    }


def _build_export_payload() -> dict:
    return {
        "version": "2.1.0",
        "exportTime": datetime.now().isoformat(),
        "settings": {
            "language": "zh-CN",
            "theme": "dark",
            "accentColor": "purple",
            "launchOnStartup": True,
            "autoSaveDraftMinutes": 3,
            "runtimeStoragePath": "/home/user/.config/obsidian-publisher/data",
            "secretStoragePath": "/home/user/.config/obsidian-publisher/secrets",
        },
    }


SYSTEM_SETTINGS_PAGE_DATA = _build_system_settings_page_data()


def register_system_settings_mock_backend(app) -> None:
    """注册系统设置页专用的伪后端接口。"""

    @app.get("/api/mock/settings/page-data")
    def system_settings_page_data():
        return jsonify(deepcopy(SYSTEM_SETTINGS_PAGE_DATA))

    @app.post("/api/mock/settings/check-update")
    def system_settings_check_update():
        return jsonify(
            {
                "message": "当前已是最新版本 v0.1.0-Beta",
                "version": "v0.1.0-Beta",
                "isLatest": True,
            }
        )

    @app.post("/api/mock/settings/save")
    def system_settings_save():
        payload = request.get_json(silent=True) or {}
        settings = payload.get("settings", {})
        return jsonify(
            {
                "message": "设置已保存到伪后端，可用于测试前端提交流程",
                "savedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "receivedSettingCount": len(settings),
            }
        )

    @app.post("/api/mock/settings/clear-cache")
    def system_settings_clear_cache():
        return jsonify(
            {
                "message": "缓存已清理，释放 156 MB 空间",
                "releasedSpace": "156 MB",
                "usedSpace": "78 MB",
            }
        )

    @app.post("/api/mock/settings/reset")
    def system_settings_reset():
        return jsonify(
            {
                "message": "设置已重置为默认值",
                "pageData": deepcopy(SYSTEM_SETTINGS_PAGE_DATA),
            }
        )

    @app.post("/api/mock/settings/clear-all-data")
    def system_settings_clear_all_data():
        return jsonify(
            {
                "message": "数据已清除，系统已恢复为初始测试数据",
                "pageData": deepcopy(SYSTEM_SETTINGS_PAGE_DATA),
            }
        )

    @app.get("/api/mock/settings/export-config")
    def system_settings_export_config():
        return jsonify(_build_export_payload())
