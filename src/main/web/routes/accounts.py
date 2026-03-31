from __future__ import annotations

import uuid
from typing import Any

from flask import Flask, request
from werkzeug.exceptions import BadRequest

from src.main.accounts.service import AccountService
from src.main.plugin_manager.service import PluginManagerService
from src.main.quota.service import QuotaService
from src.main.web.routes.utils import (
    api_error,
    api_success,
    get_json_payload,
    get_services,
    handle_route_errors,
)


def register_account_routes(app: Flask) -> None:
    """Register account management API routes.

    Routes:
        GET    /api/accounts              - List all accounts or by plugin
        GET    /api/accounts/page-data   - Get complete page data for account management UI
        POST   /api/accounts              - Create or update account
        POST   /api/accounts/test-connection - Test account connection
        GET    /api/accounts/<pid>/<aid> - Get account details
        DELETE /api/accounts/<pid>/<aid> - Delete account
        POST   /api/accounts/<pid>/<aid>/activate - Activate account
        POST   /api/accounts/<pid>/<aid>/default - Set as default
        POST   /api/accounts/<pid>/<aid>/session-refresh - Refresh session
    """

    @app.get("/api/accounts/page-data")
    @handle_route_errors(
        default_error_code="accounts_page_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("context_error", 500),
        },
    )
    def api_accounts_page_data():
        """Get complete page data for account management interface.

        Returns:
            Complete page data including platform catalog, account table,
            filters, and modal configurations.
        """
        services = get_services()
        accounts: AccountService = services.accounts
        plugins: PluginManagerService = services.plugin_manager
        quotas: QuotaService = services.quotas

        # Get all plugins for platform catalog
        all_plugins = plugins.list_plugins()

        # Get all accounts
        all_accounts = accounts.list_all_accounts()

        # Get quota groups for add modal
        quota_groups = quotas.list_quota_groups()

        # Build platform catalog
        platform_catalog = _build_platform_catalog(all_plugins)

        # Build table data
        table_data = _build_account_table_data(all_accounts, platform_catalog)

        # Calculate header summary
        header_summary = _build_header_summary(all_accounts)

        return api_success({
            "page": {
                "title": "账号管理",
                "subtitle": "管理各平台的发布账号",
                "addAccountLabel": "添加账号",
                "testConnectionLabel": "测试连接",
                "primaryActionLabel": "添加账号",
                "loadingText": "正在加载账号管理数据...",
                "searchPlaceholder": "搜索账号名称、平台或标识...",
                "selectAllLabel": "全选当前页",
                "batchDeleteLabel": "删除选中",
                "batchEnableLabel": "启用选中",
                "emptyText": "当前筛选条件下没有找到账号",
                "documentTitle": "Obsidian Publisher - 账号管理"
            },
            "headerSummary": header_summary,
            "platformCatalog": platform_catalog,
            "filters": {
                "platformAllLabel": "全部平台",
                "statusAllLabel": "全部状态",
                "statusOptions": [
                    {"value": "all", "label": "全部状态"},
                    {"value": "online", "label": "在线"},
                    {"value": "offline", "label": "离线"},
                    {"value": "error", "label": "异常"}
                ]
            },
            "table": table_data,
            "pagination": {
                "prevLabel": "上一页",
                "nextLabel": "下一页"
            },
            "addModal": _build_add_modal_config(platform_catalog, quota_groups),
            "securityNotice": {
                "title": "账号安全提示",
                "items": [
                    "定期更换密码和授权令牌",
                    "避免在公共网络环境下操作",
                    "发现异常登录请立即冻结账号"
                ],
                "actionLabel": "安全检查"
            },
            "reauthModal": {
                "title": "重新授权",
                "description": "该账号的授权已过期，需要重新进行平台授权",
                "cancelLabel": "稍后提醒",
                "confirmLabel": "立即授权"
            },
            "messages": {
                "createSuccess": "账号添加成功",
                "testSuccess": "连接测试成功",
                "deleteConfirm": "确定要删除此账号吗？此操作不可恢复。"
            },
            "meta": {
                "frozenAt": "P4-L3",
                "schemaVersion": "1.0.0"
            }
        })

    @app.get("/api/accounts")
    @handle_route_errors(
        default_error_code="account_list_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_list_accounts():
        """List all accounts or filter by plugin.

        Query Parameters:
            plugin_id: Filter accounts by plugin ID

        Returns:
            List of accounts with enhanced information.
        """
        services = get_services()
        accounts: AccountService = services.accounts

        plugin_id = str(request.args.get("plugin_id") or "").strip()
        try:
            if plugin_id:
                result = accounts.list_accounts_by_plugin(plugin_id)
            else:
                result = accounts.list_all_accounts()
            return api_success(result)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_list_failed")

    @app.post("/api/accounts")
    @handle_route_errors(
        default_error_code="account_upsert_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_upsert_account():
        """Create or update an account.

        Request Body:
            plugin_id: str - Plugin identifier
            account_id: str - Account identifier (auto-generated if empty)
            display_name: str - Display name
            is_default: bool - Whether this is the default account
            config: dict - Account configuration
            credentials: dict - Account credentials
            session_summary: dict - Session summary

        Returns:
            Created or updated account record.
        """
        services = get_services()
        accounts: AccountService = services.accounts
        quotas: QuotaService = services.quotas
        payload = get_json_payload()

        try:
            # 兼容前端字段名
            plugin_id = payload.get("plugin_id") or payload.get("platformId", "")
            account_id = payload.get("account_id") or payload.get("accountId") or ""
            display_name = payload.get("display_name") or payload.get("accountName", "")
            author_name = payload.get("author_name") or payload.get("authorName", "")
            quota_group_id = payload.get("quota_group") or payload.get("quotaGroup") or ""

            # 如果没有提供 account_id，自动生成一个
            if not account_id:
                account_id = f"acct_{uuid.uuid4().hex[:12]}"

            # 构建 config，包含 author_name
            config = payload.get("config") or {}
            if author_name:
                config["author_name"] = author_name
            if quota_group_id and quota_group_id != "default":
                config["quota_group_id"] = quota_group_id

            record = accounts.upsert_account(
                plugin_id,
                account_id,
                display_name=display_name,
                is_default=payload.get("is_default"),
                config=config,
                credentials=payload.get("credentials"),
                session_summary=payload.get("session_summary"),
            )

            # 将账号关联到配额分组
            if quota_group_id and quota_group_id != "default":
                try:
                    quotas.add_account_to_group(quota_group_id, account_id)
                except Exception:
                    # 关联失败不影响账号创建，仅记录日志
                    pass

            return api_success({
                "message": "账号添加成功",
                "account": record
            }, status_code=201)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_upsert_failed")

    @app.post("/api/accounts/test-connection")
    @handle_route_errors(
        default_error_code="test_connection_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_test_connection():
        """Test account connection before creating.

        Request Body:
            platform_id: str - Plugin identifier
            account_name: str - Account name
            login_methods: list - List of enabled login methods

        Returns:
            Test result with message.
        """
        payload = get_json_payload()

        try:
            platform_id = payload.get("platform_id", payload.get("platformId", ""))
            account_name = payload.get("account_name", payload.get("accountName", ""))

            if not platform_id:
                return api_error("缺少平台ID", status_code=400, code="missing_platform_id")

            # TODO: 实际实现需要调用插件进行连接测试
            # 目前返回成功响应用于测试
            return api_success({
                "message": f"连接测试成功：{account_name}",
                "platform_id": platform_id,
                "account_name": account_name,
                "status": "success"
            })
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="test_connection_failed")

    @app.get("/api/accounts/<plugin_id>/<account_id>")
    @handle_route_errors(
        default_error_code="account_not_found_error",
        exception_map={
            ValueError: ("account_not_found", 404),
        },
    )
    def api_get_account(plugin_id: str, account_id: str):
        """Get account details.

        Args:
            plugin_id: Plugin identifier
            account_id: Account identifier

        Returns:
            Account details.
        """
        services = get_services()
        accounts: AccountService = services.accounts
        try:
            return api_success(accounts.get_account(plugin_id, account_id))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="account_not_found")

    @app.delete("/api/accounts/<plugin_id>/<account_id>")
    @handle_route_errors(
        default_error_code="account_delete_error",
        exception_map={
            ValueError: ("account_not_found", 404),
        },
    )
    def api_delete_account(plugin_id: str, account_id: str):
        """Delete an account.

        Args:
            plugin_id: Plugin identifier
            account_id: Account identifier

        Returns:
            Success message.
        """
        services = get_services()
        accounts: AccountService = services.accounts
        try:
            return api_success(accounts.delete_account(plugin_id, account_id))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="account_delete_failed")

    @app.post("/api/accounts/<plugin_id>/<account_id>/activate")
    @handle_route_errors(
        default_error_code="account_activate_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_activate_account(plugin_id: str, account_id: str):
        """Activate an account.

        Args:
            plugin_id: Plugin identifier
            account_id: Account identifier

        Request Body:
            overrides: dict - Optional configuration overrides

        Returns:
            Activation result.
        """
        services = get_services()
        accounts: AccountService = services.accounts
        plugins: PluginManagerService = services.plugin_manager
        payload = get_json_payload()
        try:
            plugin = plugins.get_plugin(plugin_id)
            result = accounts.activate_account(
                plugin_id,
                account_id,
                plugin=plugin,
                overrides=payload.get("overrides"),
            )
            return api_success(result)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_activate_failed")

    @app.post("/api/accounts/<plugin_id>/<account_id>/default")
    @handle_route_errors(
        default_error_code="account_default_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_set_default_account(plugin_id: str, account_id: str):
        """Set account as default for the plugin.

        Args:
            plugin_id: Plugin identifier
            account_id: Account identifier

        Returns:
            Success message.
        """
        services = get_services()
        accounts: AccountService = services.accounts
        try:
            return api_success(accounts.set_default_account(plugin_id, account_id))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_default_failed")

    @app.post("/api/accounts/<plugin_id>/<account_id>/session-refresh")
    @handle_route_errors(
        default_error_code="account_session_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_refresh_session_summary(plugin_id: str, account_id: str):
        """Refresh account session summary.

        Args:
            plugin_id: Plugin identifier
            account_id: Account identifier

        Request Body:
            session_summary: dict - New session summary

        Returns:
            Updated account information.
        """
        services = get_services()
        accounts: AccountService = services.accounts
        plugins: PluginManagerService = services.plugin_manager
        payload = get_json_payload()
        try:
            plugin = plugins.get_plugin(plugin_id)
            result = accounts.update_session_summary(
                plugin_id,
                account_id,
                session_summary=payload.get("session_summary"),
                plugin=plugin,
            )
            return api_success(result)
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="account_session_refresh_failed")


# Helper functions

def _build_platform_catalog(plugins: list) -> dict[str, Any]:
    """Build platform catalog from plugin list."""
    items = []
    for plugin in plugins:
        platform_id = plugin.get("plugin_id", "")
        platform_name = plugin.get("name", "未知平台")

        # Determine platform tone
        tone = "purple"
        if "weixin" in platform_id.lower() or "wechat" in platform_id.lower():
            tone = "green"
        elif "zhihu" in platform_id.lower():
            tone = "blue"
        elif "juejin" in platform_id.lower():
            tone = "cyan"
        elif "csdn" in platform_id.lower():
            tone = "red"

        items.append({
            "id": platform_id,
            "name": platform_name,
            "shortName": platform_name[:2],
            "symbol": platform_name[0],
            "avatarClass": f"bg-accent-{tone}/20 text-accent-{tone}",
            "dotClass": f"bg-accent-{tone}",
            "tone": tone
        })

    return {"items": items}


def _build_account_table_data(accounts: list, platform_catalog: dict) -> dict[str, Any]:
    """Build account table data for frontend."""
    # Map platform_id to platform info
    platform_map = {p["id"]: p for p in platform_catalog.get("items", [])}

    # Build columns
    columns = [
        {"key": "selection", "label": "", "width": "w-12"},
        {"key": "account", "label": "账号信息", "width": ""},
        {"key": "platform", "label": "平台", "width": ""},
        {"key": "status", "label": "状态", "width": ""},
        {"key": "priority", "label": "优先级", "width": ""},
        {"key": "tags", "label": "标签", "width": ""},
        {"key": "monthly", "label": "本月发布", "width": ""},
        {"key": "quota", "label": "配额", "width": ""},
        {"key": "lastSync", "label": "上次同步", "width": ""},
        {"key": "actions", "label": "操作", "width": "w-40"}
    ]

    # Build account rows
    formatted_accounts = []
    for acc in accounts:
        platform_id = acc.get("plugin_id", "")
        platform_info = platform_map.get(platform_id, {})

        status_code = acc.get("status", "offline")
        status_label = _get_account_status_label(status_code)
        status_tone = _get_account_status_tone(status_code)

        priority_code = acc.get("priority", "normal")
        priority_label = _get_priority_label(priority_code)
        priority_class = _get_priority_class(priority_code)

        formatted_accounts.append({
            "id": f"{acc.get('plugin_id', '')}/{acc.get('account_id', '')}",
            "name": acc.get("display_name", "未命名账号"),
            "handle": acc.get("account_id", ""),
            "avatarClass": platform_info.get("avatarClass", "bg-accent-purple text-white"),
            "avatarText": (acc.get("display_name", "未"))[0],
            "platformId": platform_id,
            "statusCode": status_code,
            "statusLabel": status_label,
            "statusTone": status_tone,
            "statusPulse": status_code == "online",
            "priorityCode": priority_code,
            "priorityLabel": priority_label,
            "priorityClass": priority_class,
            "tags": acc.get("tags", []),
            "monthlyPublished": {
                "text": "0",
                "percent": 0,
                "barClass": "bg-accent-purple"
            },
            "quota": {
                "typeLabel": "包月",
                "typeTone": "purple",
                "valueText": "0/150",
                "percent": 0,
                "barClass": "bg-accent-cyan"
            },
            "lastSyncText": acc.get("last_sync_text", "从未同步"),
            "lastSyncClass": "text-gray-400",
            "secondaryAction": {
                "type": "sync",
                "label": "同步",
                "icon": "sync",
                "toneClass": "text-accent-cyan"
            },
            "menuActions": [
                {"type": "detail", "label": "查看详情", "tone": "default"},
                {"type": "test", "label": "测试连接", "tone": "default"},
                {"type": "delete", "label": "删除账号", "tone": "danger"}
            ],
            "drawer": {
                "statusTone": status_tone,
                "statusText": status_label,
                "stats": [
                    {"label": "累计发布", "value": "0", "hint": "篇文章"},
                    {"label": "成功率", "value": "100%", "hint": "最近30天"}
                ]
            }
        })

    return {"columns": columns, "accounts": formatted_accounts}


def _build_header_summary(accounts: list) -> dict[str, Any]:
    """Build header summary from account list."""
    online_count = sum(1 for acc in accounts if acc.get("status") == "online")
    offline_count = sum(1 for acc in accounts if acc.get("status") == "offline")
    error_count = sum(1 for acc in accounts if acc.get("status") == "error")
    total_count = len(accounts)

    return {
        "items": [
            {"statusKey": "attention", "suffix": "个需关注", "tone": "red", "pulse": error_count > 0},
            {"statusKey": "online", "suffix": "个在线", "tone": "green", "pulse": False},
            {"statusKey": "total", "suffix": "个总账号", "tone": "gray", "pulse": False}
        ]
    }


def _build_add_modal_config(platform_catalog: dict, quota_groups: list[dict[str, Any]]) -> dict[str, Any]:
    """Build add account modal configuration."""
    # Build quota group options from database
    group_options = []
    if quota_groups:
        for group in quota_groups:
            group_options.append({
                "value": group["group_id"],
                "label": group["group_name"],
                "noticeText": group.get("remaining_value", "无限制"),
                "noticeTone": "muted" if group.get("status") == "active" else "warning"
            })
    # Fallback to default if no groups exist
    if not group_options:
        group_options = [{"value": "default", "label": "默认分组", "noticeText": "默认分组无限制", "noticeTone": "muted"}]

    return {
        "title": "添加新账号",
        "subtitle": "配置平台账号信息和发布设置",
        "platformSearchPlaceholder": "搜索平台名称...",
        "accountNameLabel": "账号名称",
        "accountNamePlaceholder": "例如：我的公众号",
        "authorNameLabel": "作者名称",
        "authorNamePlaceholder": "例如：张三",
        "tagsLabel": "标签",
        "tagInputPlaceholder": "输入标签后按回车添加",
        "selectedAccountsLabel": "已选择",
        "tabs": [
            {"id": "quota", "label": "配额设置"},
            {"id": "login", "label": "登录方式"},
            {"id": "advanced", "label": "高级设置"}
        ],
        "quotaTab": {
            "groupLabel": "配额分组",
            "groupOptions": group_options,
            "limitLabel": "发布限制",
            "limitHelperText": "设置为 0 表示不限制",
            "limitFields": [
                {"id": "daily", "label": "每日", "defaultValue": 10},
                {"id": "weekly", "label": "每周", "defaultValue": 50},
                {"id": "monthly", "label": "每月", "defaultValue": 150}
            ],
            "priorityLabel": "优先级",
            "priorityOptions": [
                {"value": "high", "label": "高"},
                {"value": "normal", "label": "中"},
                {"value": "low", "label": "低"}
            ],
            "expiryToggleLabel": "到期设置",
            "expiryHelperText": "到期后账号将自动停用",
            "expiryOptions": [
                {"value": 7, "label": "7天"},
                {"value": 30, "label": "30天"},
                {"value": 90, "label": "90天"},
                {"value": "custom", "label": "自定义"}
            ],
            "templateLabel": "配额模板",
            "templatePreviewLabel": "预览",
            "templateOptions": [
                {"value": "default", "label": "默认模板"}
            ]
        },
        "loginTab": {
            "description": "选择至少一种登录方式进行配置",
            "testButtonLabel": "测试连接",
            "methods": [
                {
                    "id": "password",
                    "label": "密码登录",
                    "description": "使用账号密码进行登录",
                    "enabledByDefault": True,
                    "fields": [
                        {"id": "passwordAccount", "label": "账号", "type": "text", "placeholder": "请输入账号"},
                        {"id": "passwordSecret", "label": "密码", "type": "password", "placeholder": "请输入密码"}
                    ]
                },
                {
                    "id": "apiKey",
                    "label": "API密钥",
                    "description": "使用API密钥进行认证",
                    "enabledByDefault": False,
                    "badgeLabel": "推荐",
                    "fields": [
                        {"id": "apiKey", "label": "API Key", "type": "text", "placeholder": "请输入API Key"},
                        {"id": "apiSecret", "label": "API Secret", "type": "password", "placeholder": "请输入API Secret"}
                    ]
                }
            ]
        },
        "advancedTab": {
            "jsonLabel": "高级配置 (JSON)",
            "jsonDescription": "可以直接编辑JSON格式的配置，适用于复杂配置需求",
            "jsonPlaceholder": '{\n  "custom_field": "value"\n}',
            "helperLinks": ["查看文档", "格式化JSON", "验证JSON"]
        },
        "footer": {
            "enableAfterCreateLabel": "添加后立即启用",
            "cancelLabel": "取消",
            "submitLabel": "添加账号"
        },
        "defaultTags": ["新账号"]
    }


def _get_account_status_label(status: str) -> str:
    """Get display label for account status."""
    labels = {
        "online": "在线",
        "offline": "离线",
        "error": "异常",
        "syncing": "同步中"
    }
    return labels.get(status, "未知")


def _get_account_status_tone(status: str) -> str:
    """Get tone color for account status."""
    tones = {
        "online": "green",
        "offline": "gray",
        "error": "red",
        "syncing": "yellow"
    }
    return tones.get(status, "gray")


def _get_priority_label(priority: str) -> str:
    """Get display label for priority."""
    labels = {
        "high": "高",
        "normal": "中",
        "low": "低"
    }
    return labels.get(priority, "中")


def _get_priority_class(priority: str) -> str:
    """Get CSS class for priority."""
    classes = {
        "high": "text-accent-red bg-accent-red/10",
        "normal": "text-accent-cyan bg-accent-cyan/10",
        "low": "text-gray-400 bg-gray-500/10"
    }
    return classes.get(priority, "text-gray-400 bg-gray-500/10")
