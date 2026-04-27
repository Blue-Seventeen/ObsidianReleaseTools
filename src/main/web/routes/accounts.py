from __future__ import annotations

import uuid
from pathlib import Path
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
        GET    /api/accounts/tags        - List all existing tags with optional filter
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
            description = payload.get("description") or payload.get("accountDescription", "")
            author_name = payload.get("author_name") or payload.get("authorName", "")
            tags = payload.get("tags", [])
            quota_group_id = payload.get("quota_group") or payload.get("quotaGroup") or ""

            # 如果没有提供 account_id，自动生成一个
            if not account_id:
                account_id = f"acct_{uuid.uuid4().hex[:12]}"

            # 构建 config，包含 author_name 和 tags
            config = payload.get("config") or {}
            if author_name:
                config["author_name"] = author_name
            if tags:
                config["tags"] = tags
            if quota_group_id and quota_group_id != "default":
                config["quota_group_id"] = quota_group_id

            record = accounts.upsert_account(
                plugin_id,
                account_id,
                display_name=display_name,
                description=description,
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

    @app.get("/api/accounts/tags")
    @handle_route_errors(
        default_error_code="tags_list_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_list_account_tags():
        """List all existing tags from accounts.

        Query Parameters:
            q: Filter tags by prefix (optional)

        Returns:
            List of unique tags with usage count.
        """
        import json
        from collections import Counter

        services = get_services()
        accounts: AccountService = services.accounts

        query = str(request.args.get("q", "")).strip().lower()

        try:
            # Get all accounts
            all_accounts = accounts.list_all_accounts()

            # Extract all tags from config
            all_tags: list[str] = []
            for account in all_accounts:
                config = account.get("config", {})
                tags = config.get("tags", [])
                if isinstance(tags, list):
                    all_tags.extend([str(tag) for tag in tags if tag])

            # Count tag usage
            tag_counts = Counter(all_tags)

            # Filter by query if provided
            if query:
                filtered_tags = [
                    {"tag": tag, "count": count}
                    for tag, count in tag_counts.items()
                    if query in tag.lower()
                ]
            else:
                filtered_tags = [
                    {"tag": tag, "count": count}
                    for tag, count in tag_counts.items()
                ]

            # Sort by count (descending) then by name
            filtered_tags.sort(key=lambda x: (-x["count"], x["tag"]))

            return api_success({
                "tags": filtered_tags,
                "total": len(filtered_tags)
            })
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="tags_list_failed")

    # ===== QR Code Login Routes =====

    @app.post("/api/accounts/qrcode-login/start")
    @handle_route_errors(
        default_error_code="qrcode_login_start_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_start_qrcode_login():
        """Start a QR code login flow.

        Request Body:
            plugin_id: str - Plugin identifier (e.g., "plugin-mp.weixin.qq.com")
            account_id: str - Optional account ID to update
            display_name: str - Optional display name for new account

        Returns:
            Task info with task_id for polling status.
        """
        from src.main.accounts.qrcode_login_service import get_qrcode_login_service
        from src.main.accounts.qrcode_worker import QrcodeLoginWorker

        services = get_services()
        payload = get_json_payload()

        plugin_id = (payload.get("plugin_id") or "").strip()
        if not plugin_id:
            return api_error("缺少 plugin_id", status_code=400, code="missing_plugin_id")

        account_id = (payload.get("account_id") or "").strip() or None
        display_name = (payload.get("display_name") or "").strip() or None

        # Verify plugin exists and supports QR code login
        plugin = services.plugin_manager.get_plugin(plugin_id)
        if plugin is None:
            return api_error(f"插件未找到: {plugin_id}", status_code=404, code="plugin_not_found")

        capabilities = plugin.get_capabilities()
        if not capabilities.get("qrcode_login") and "qrcode" not in capabilities.get("challenge_types", []):
            return api_error("该插件不支持扫码登录", status_code=400, code="qrcode_not_supported")

        # Create task
        qrcode_service = get_qrcode_login_service()
        task = qrcode_service.create_task(
            plugin_id=plugin_id,
            account_id=account_id,
            display_name=display_name,
        )

        # Start background worker
        worker = QrcodeLoginWorker(
            plugin_manager=services.plugin_manager,
            account_service=services.accounts,
            qrcode_service=qrcode_service,
            browser_provider=services.browser.get_provider(),
        )
        worker.start_task(task.task_id)

        return api_success(task.to_dict(), status_code=202)

    @app.get("/api/accounts/qrcode-login/status/<task_id>")
    @handle_route_errors(
        default_error_code="qrcode_login_status_error",
    )
    def api_get_qrcode_login_status(task_id: str):
        """Get QR code login task status.

        Args:
            task_id: Task identifier

        Returns:
            Current task status with QR image URL if available.
        """
        from src.main.accounts.qrcode_login_service import get_qrcode_login_service

        qrcode_service = get_qrcode_login_service()
        task = qrcode_service.get_task(task_id)

        if task is None:
            return api_error("任务不存在或已过期", status_code=404, code="task_not_found")

        result = task.to_dict()

        # Add QR image URL if available
        if task.qr_image_path:
            result["qr_image_url"] = f"/api/accounts/qrcode-login/qr/{task_id}"

        return api_success(result)

    @app.get("/api/accounts/qrcode-login/qr/<task_id>")
    def api_get_qrcode_image(task_id: str):
        """Get QR code image.

        Args:
            task_id: Task identifier

        Returns:
            PNG image of QR code.
        """
        from flask import send_file
        from werkzeug.exceptions import NotFound

        from src.main.accounts.qrcode_login_service import get_qrcode_login_service

        qrcode_service = get_qrcode_login_service()
        task = qrcode_service.get_task(task_id)

        if task is None:
            raise NotFound("任务不存在或已过期")

        if not task.qr_image_path:
            raise NotFound("二维码图片不存在")

        qr_path = Path(task.qr_image_path)
        if not qr_path.exists():
            raise NotFound("二维码图片文件不存在")

        return send_file(str(qr_path), mimetype="image/png")

    @app.post("/api/accounts/qrcode-login/cancel/<task_id>")
    @handle_route_errors(
        default_error_code="qrcode_login_cancel_error",
    )
    def api_cancel_qrcode_login(task_id: str):
        """Cancel a QR code login task.

        Args:
            task_id: Task identifier

        Returns:
            Cancellation confirmation.
        """
        from src.main.accounts.qrcode_login_service import get_qrcode_login_service, QrcodeLoginStatus

        qrcode_service = get_qrcode_login_service()
        task = qrcode_service.get_task(task_id)

        if task is None:
            return api_error("任务不存在或已过期", status_code=404, code="task_not_found")

        # Only cancel if task is in a cancellable state
        if task.status in (QrcodeLoginStatus.BROWSER_OPENING, QrcodeLoginStatus.WAITING_SCAN, QrcodeLoginStatus.SCANNED):
            try:
                services = get_services()
                plugin = services.plugin_manager.get_plugin(task.plugin_id)
                cancel_method = getattr(plugin, "cancel_qrcode_login", None)
                if callable(cancel_method):
                    cancel_method({"task_id": task_id})
            except Exception:
                pass
            qrcode_service.cancel_task(task_id)

        return api_success({"cancelled": True, "task_id": task_id})

    @app.post("/api/accounts/qrcode-login/refresh/<task_id>")
    @handle_route_errors(
        default_error_code="qrcode_login_refresh_error",
    )
    def api_refresh_qrcode(task_id: str):
        """Refresh QR code for a login task.

        Args:
            task_id: Task identifier

        Returns:
            Updated task status.
        """
        from src.main.accounts.qrcode_login_service import get_qrcode_login_service, QrcodeLoginStatus

        qrcode_service = get_qrcode_login_service()
        task = qrcode_service.get_task(task_id)

        if task is None:
            return api_error("任务不存在或已过期", status_code=404, code="task_not_found")

        # Only refresh if waiting for scan
        if task.status == QrcodeLoginStatus.WAITING_SCAN:
            refreshed = False
            try:
                services = get_services()
                plugin = services.plugin_manager.get_plugin(task.plugin_id)
                refresh_method = getattr(plugin, "refresh_qrcode_login", None)
                if callable(refresh_method):
                    response = refresh_method({"task_id": task_id})
                    if isinstance(response, dict) and response.get("ok", False):
                        result = response.get("result") or {}
                        task_payload = response.get("task") or {}
                        challenge = response.get("challenge") or {}
                        challenge_payload = challenge.get("payload") or {}
                        qr_image_path = (
                            result.get("qr_image_path")
                            or task_payload.get("qr_image_path")
                            or challenge_payload.get("qr_image_path")
                        )
                        qrcode_service.update_task(
                            task_id,
                            status_text=task_payload.get("status_text") or result.get("status_text") or response.get("message"),
                            qr_image_path=str(qr_image_path) if qr_image_path else None,
                        )
                        refreshed = True
            except Exception:
                pass
            if refreshed:
                task = qrcode_service.get_task(task_id) or task
                return api_success(task.to_dict())
            qrcode_service.update_task(
                task_id,
                status_text="正在刷新二维码...",
            )
            # The worker thread will handle the actual refresh

        return api_success(task.to_dict())

    # ===== Test Connection Routes =====

    @app.post("/api/accounts/<plugin_id>/<account_id>/test-connection")
    @handle_route_errors(
        default_error_code="test_connection_error",
    )
    def api_test_account_connection(plugin_id: str, account_id: str):
        """Test account connection by injecting credentials into browser.

        This endpoint starts a background task that:
        1. Loads credentials from encrypted database
        2. Creates a clean browser instance
        3. Injects cookies and navigates to platform
        4. Verifies login status

        Args:
            plugin_id: Plugin identifier
            account_id: Account identifier

        Returns:
            Task info with task_id for polling status.
        """
        from src.main.accounts.test_service import get_account_test_service

        services = get_services()

        # Verify account exists
        try:
            account = services.accounts.get_account(plugin_id, account_id)
            if not account:
                return api_error("账号不存在", status_code=404, code="account_not_found")
        except Exception:
            return api_error("账号不存在", status_code=404, code="account_not_found")

        # Create test task
        test_service = get_account_test_service()
        task = test_service.create_task(
            plugin_id=plugin_id,
            account_id=account_id,
        )

        # Run test in background thread
        import threading
        thread = threading.Thread(
            target=test_service.run_test,
            args=(task.task_id, services.plugin_manager, services.accounts),
            name=f"test-connection-{task.task_id}",
            daemon=True,
        )
        thread.start()

        return api_success({
            "task_id": task.task_id,
            "status": task.status,
            "status_text": task.status_text,
        }, status_code=202)

    @app.get("/api/accounts/test-connection/<task_id>")
    @handle_route_errors(
        default_error_code="test_connection_status_error",
    )
    def api_get_test_connection_status(task_id: str):
        """Get test connection task status.

        Args:
            task_id: Task identifier

        Returns:
            Current task status.
        """
        from src.main.accounts.test_service import get_account_test_service

        test_service = get_account_test_service()
        task = test_service.get_task(task_id)

        if task is None:
            return api_error("任务不存在或已过期", status_code=404, code="task_not_found")

        return api_success({
            "task_id": task.task_id,
            "plugin_id": task.plugin_id,
            "account_id": task.account_id,
            "status": task.status,
            "status_text": task.status_text,
            "error_message": task.error_message,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        })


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

        # Extract config fields for status, priority, tags
        config = acc.get("config", {}) or {}
        status_code = config.get("status", "offline")
        status_label = _get_account_status_label(status_code)
        status_tone = _get_account_status_tone(status_code)

        priority_code = config.get("priority_code", "normal")
        priority_label = _get_priority_label(priority_code)
        priority_class = _get_priority_class(priority_code)

        # Handle tags - they can be in config.tags or directly in acc.tags
        tags_data = config.get("tags", [])
        if not tags_data and acc.get("tags"):
            tags_data = acc.get("tags", [])
        # Convert string tags to object format expected by frontend
        tags_list = []
        for tag in (tags_data or []):
            if isinstance(tag, str):
                tags_list.append({"label": tag, "className": "bg-accent-purple/20 text-accent-purple"})
            else:
                tags_list.append(tag)

        formatted_accounts.append({
            "id": f"{acc.get('plugin_id', '')}/{acc.get('account_id', '')}",
            "name": acc.get("display_name", "未命名账号"),
            "handle": acc.get("account_id", ""),
            "avatarClass": platform_info.get("avatarClass", "bg-accent-purple text-white"),
            "avatarText": (acc.get("display_name", "未") or "未")[0],
            "platformId": platform_id,
            "statusCode": status_code,
            "statusLabel": status_label,
            "statusTone": status_tone,
            "statusPulse": status_code == "online",
            "priorityCode": priority_code,
            "priorityLabel": priority_label,
            "priorityClass": priority_class,
            "tags": tags_list,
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
    def get_status(acc):
        config = acc.get("config", {}) or {}
        return config.get("status", "offline")

    online_count = sum(1 for acc in accounts if get_status(acc) == "online")
    offline_count = sum(1 for acc in accounts if get_status(acc) == "offline")
    error_count = sum(1 for acc in accounts if get_status(acc) == "error")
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
    # Build quota group options from database with full display info
    group_options = []
    if quota_groups:
        for group in quota_groups:
            quota_type = group.get("quota_type", "time")
            is_time_card = quota_type == "time"

            # Get usage summary for daily used/limit
            usage_summary = group.get("usage_summary", {})

            group_options.append({
                "value": group.get("group_id", ""),
                "label": group.get("group_name", "未命名"),
                "quotaType": quota_type,
                "remainingValue": group.get("remaining_value", "0"),
                "remainingHint": group.get("remaining_hint", ""),
                "usedPercent": group.get("progress_percent", 0),
                "progressText": group.get("progress_text", ""),
                "status": group.get("status", "active"),
                "statusTone": group.get("status_tone", "green"),
                "quotaTypeLabel": group.get("quota_type_label", "时长卡"),
                "tone": group.get("tone", "cyan"),
                # Time card fields
                "dailyUsed": usage_summary.get("daily_used", usage_summary.get("net_consumption", 0)),
                "dailyLimit": group.get("daily_limit", 10),
                # Balance card fields
                "totalUsed": group.get("used_quota", usage_summary.get("net_consumption", 0)),
                "totalLimit": group.get("total_quota", 10),
            })
    # Fallback to default if no groups exist
    if not group_options:
        group_options = [{
            "value": "default",
            "label": "默认分组",
            "quotaType": "time",
            "remainingValue": "无限制",
            "remainingHint": "默认分组",
            "usedPercent": 0,
            "progressText": "",
            "status": "active",
            "statusTone": "gray",
            "quotaTypeLabel": "默认",
            "tone": "gray",
            "dailyUsed": 0,
            "dailyLimit": 0,
            "totalUsed": 0,
            "totalLimit": 0,
        }]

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
            {"id": "quota", "label": "基础设置"},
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
            "templateLabel": "风格模板",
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
                    "id": "credential",
                    "label": "凭据登录（扫码 / 自动注入）",
                    "description": "启动后打开浏览器进行扫码登录，自动保存凭据用于下次自动注入。",
                    "enabledByDefault": True,
                    "badgeLabel": "推荐",
                    "buttonLabel": "启动扫码登录",
                    "fields": []
                },
                {
                    "id": "password",
                    "label": "密码登录",
                    "description": "使用账号密码进行登录",
                    "enabledByDefault": False,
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
