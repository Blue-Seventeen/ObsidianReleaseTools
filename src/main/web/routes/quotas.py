"""Quota management routes for the web platform."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Any

from flask import request
from werkzeug.exceptions import BadRequest

from src.main.quota.service import QuotaService
from src.main.quota.models import QuotaType, QuotaStatus, SubscriptionStatus
from src.main.web.routes.utils import (
    api_error,
    api_success,
    get_json_payload,
    get_services,
    handle_route_errors,
)


def _payload_int(payload: dict[str, Any], *keys: str, default: int = 0) -> int:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return int(value)
    return default


def _payload_validity_days(
    payload: dict[str, Any],
    *keys: str,
    default: int | None = 30,
) -> int | None:
    for key in keys:
        value = payload.get(key)
        if value in (None, ""):
            continue
        if isinstance(value, str) and value.strip().lower() == "custom":
            return None
        return int(value)
    return default


def _normalize_custom_expiry(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError("customExpiryDate is required when validity is custom.")

    try:
        if len(text) == 10:
            expires_at = datetime.fromisoformat(f"{text}T23:59:59+00:00")
        else:
            expires_at = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("customExpiryDate must be an ISO date or datetime.") from exc

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at.isoformat()


def register_quota_routes(app) -> None:
    """Register quota management API routes.

    Routes:
        GET    /api/mock/quotas/page-data - Get complete page data (mock endpoint)
        GET    /api/quotas/page-data - Get complete page data for quota management
        GET    /api/quotas/groups    - List quota groups
        GET    /api/quotas/groups/<id> - Get quota group details
        POST   /api/quotas/groups    - Create quota group
        DELETE /api/quotas/groups/<id> - Delete quota group
        POST   /api/quotas/renew     - Renew/recharge subscription
        GET    /api/quotas/subscriptions - List subscriptions
        GET    /api/quotas/subscriptions/<id> - Get subscription details
        POST   /api/quotas/subscriptions - Create subscription
        GET    /api/quotas/usage      - Get usage history
    """

    @app.get("/api/mock/quotas/page-data")
    @app.get("/api/quotas/page-data")
    @handle_route_errors(
        default_error_code="quota_page_error",
        exception_map={
            ValueError: ("invalid_input", 400),
            RuntimeError: ("context_error", 500),
        },
    )
    def api_quota_page_data():
        """Get complete page data for quota management interface.

        Returns:
            Complete page data including overview cards, quota groups,
            subscriptions, and configuration for the quota management UI.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas

        # Get overview statistics
        overview = quota_service.get_overview_statistics()

        # Get quota groups with enhanced information
        quota_groups = quota_service.list_quota_groups()

        # Get subscriptions
        subscriptions = quota_service.list_subscriptions()

        # Format quota groups for frontend
        formatted_groups = _format_quota_groups_for_frontend(quota_groups)

        # Format subscriptions for frontend
        formatted_subscriptions = _format_subscriptions_for_frontend(subscriptions)

        return api_success({
            "page": {
                "title": "配额管理",
                "subtitle": "创建和管理配额分组，配置发布策略与预警规则",
                "primaryActionLabel": "创建配额分组",
                "exportLabel": "导出报表",
                "searchPlaceholder": "搜索配额分组...",
                "emptyText": "没有符合当前筛选条件的配额分组。",
            },
            "headerSummary": {
                "items": [
                    {"tone": "cyan", "label": f"{overview['time_groups']} 个时长卡分组", "pulse": True},
                    {"tone": "green", "label": f"{overview['balance_groups']} 个余额卡分组", "pulse": True},
                    {"tone": "yellow", "label": f"{overview['alert_count']} 个预警", "pulse": True},
                ]
            },
            "overviewCards": _build_overview_cards(overview, quota_groups),
            "filters": {
                "typeOptions": [
                    {"value": "all", "label": "全部类型"},
                    {"value": "time", "label": "时长卡"},
                    {"value": "balance", "label": "余额卡"},
                ],
                "statusOptions": [
                    {"value": "all", "label": "全部状态"},
                    {"value": "active", "label": "生效中"},
                    {"value": "warning", "label": "预警中"},
                    {"value": "expiring", "label": "即将到期"},
                    {"value": "expired", "label": "已过期"},
                    {"value": "suspended", "label": "已停用"},
                ]
            },
            "quotaGroups": formatted_groups,
            "subscriptions": {
                "title": "我的订阅",
                "subtitle": f"共 {len(formatted_subscriptions)} 个有效订阅，左右滑动查看更多",
                "items": formatted_subscriptions,
                "purchaseCard": {
                    "label": "购买新订阅"
                }
            },
            "strategyConfig": _build_strategy_config(),
            "createModal": _build_create_modal_config(subscriptions),
            "renewModal": _build_renew_modal_config(),
            "pagination": {
                "prevLabel": "上一页",
                "nextLabel": "下一页",
            },
            "meta": {
                "frozenAt": "P4-L3",
                "schemaVersion": "1.0.0",
            }
        })

    @app.get("/api/quotas/groups")
    @handle_route_errors(
        default_error_code="quota_groups_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_list_quota_groups():
        """List quota groups with optional filtering.

        Query Parameters:
            status: Filter by status (active, warning, expiring, expired, suspended)
            type: Filter by quota type (time, balance)

        Returns:
            List of quota groups with enhanced display information.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas

        status_filter = request.args.get("status")
        type_filter = request.args.get("type")

        # Convert string filters to enums
        status = None
        if status_filter and status_filter != "all":
            try:
                status = QuotaStatus(status_filter)
            except ValueError:
                raise BadRequest(f"Invalid status: {status_filter}")

        quota_type = None
        if type_filter and type_filter != "all":
            try:
                quota_type = QuotaType(type_filter)
            except ValueError:
                raise BadRequest(f"Invalid quota type: {type_filter}")

        groups = quota_service.list_quota_groups(status=status, quota_type=quota_type)
        formatted_groups = _format_quota_groups_for_frontend(groups)

        return api_success({"groups": formatted_groups, "total": len(formatted_groups)})

    @app.get("/api/quotas/groups/<group_id>")
    @handle_route_errors(
        default_error_code="quota_group_error",
        exception_map={
            ValueError: ("group_not_found", 404),
        },
    )
    def api_get_quota_group(group_id: str):
        """Get detailed quota group information.

        Args:
            group_id: Quota group identifier

        Returns:
            Detailed quota group information with usage summary and accounts.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas

        group = quota_service.get_quota_group(group_id)
        return api_success(group)

    @app.post("/api/mock/quotas/groups")
    @app.post("/api/quotas/groups")
    @handle_route_errors(
        default_error_code="quota_group_create_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_create_quota_group():
        """Create a new quota group.

        Request Body:
            groupName: str - Group name
            groupDesc: str - Group description
            quotaType: str - Quota type (time/balance)
            subscriptionId: str | None - Existing subscription ID
            dailyLimit: int - Daily publish limit
            weeklyLimit: int - Weekly publish limit
            monthlyLimit: int - Monthly publish limit
            validityDays: int | None - Validity period in days (for time cards)
            selectedAccountIds: list[str] - Account IDs to associate

        Returns:
            Created quota group with message.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas
        payload = get_json_payload()

        # Determine quota type
        quota_type_str = payload.get("quotaType", "time")
        quota_type = QuotaType.TIME if quota_type_str == "time" else QuotaType.BALANCE
        custom_expiry_at = None
        validity_days = None
        if quota_type == QuotaType.TIME:
            validity_days = _payload_validity_days(payload, "validityDays", "validity", default=30)
            if validity_days is None:
                custom_expiry_at = _normalize_custom_expiry(payload.get("customExpiryDate"))

        # Create subscription if not provided
        subscription_id = payload.get("subscriptionId")
        if not subscription_id:
            subscription = quota_service.create_subscription(
                plan_code="default",
                subscription_name=payload.get("groupName", "未命名配额"),
                quota_type=quota_type,
                total_quota=_payload_int(payload, "totalQuota", "total", default=150),
                valid_days=validity_days if quota_type == QuotaType.TIME else None,
            )
            if custom_expiry_at:
                subscription.expires_at = custom_expiry_at
                quota_service._repository.update_subscription(subscription)
            subscription_id = subscription.subscription_id

        # Create quota group
        group = quota_service.create_quota_group(
            group_name=payload.get("groupName", "未命名配额"),
            group_desc=payload.get("groupDesc", ""),
            quota_type=quota_type,
            subscription_id=subscription_id,
            daily_limit=_payload_int(payload, "dailyLimit", "daily", default=0),
            weekly_limit=_payload_int(payload, "weeklyLimit", "weekly", default=0),
            monthly_limit=_payload_int(payload, "monthlyLimit", "monthly", default=0),
            expires_after_days=validity_days if quota_type == QuotaType.TIME else None,
        )
        if custom_expiry_at:
            group.validity_mode = "custom_date"
            group.expires_at = custom_expiry_at
            group.meta_json = {
                **(group.meta_json or {}),
                "customExpiryDate": payload.get("customExpiryDate"),
            }
            quota_service._repository.update_quota_group(group)

        # Add selected accounts
        selected_account_ids = payload.get("selectedAccountIds", [])
        for account_id in selected_account_ids:
            try:
                quota_service.add_account_to_group(group.group_id, account_id)
            except Exception:
                pass  # Log error but continue

        # Return created group - use formatted structure for frontend
        group_dict = quota_service.get_quota_group(group.group_id)
        formatted_groups = _format_quota_groups_for_frontend([group_dict])
        formatted_group = formatted_groups[0] if formatted_groups else {}

        return api_success({
            "group": formatted_group,
            "message": f'已创建配额分组"{group.group_name}"'
        }, status_code=201)

    @app.delete("/api/quotas/groups/<group_id>")
    @handle_route_errors(
        default_error_code="quota_group_delete_error",
        exception_map={
            ValueError: ("group_not_found", 404),
        },
    )
    def api_delete_quota_group(group_id: str):
        """Delete a quota group.

        Args:
            group_id: Quota group identifier

        Returns:
            Success message.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas

        quota_service._repository.delete_quota_group(group_id)
        return api_success({"message": f"已删除配额分组 {group_id}"})

    @app.put("/api/quotas/groups/<group_id>/subscription")
    @handle_route_errors(
        default_error_code="quota_group_update_error",
        exception_map={
            ValueError: ("group_not_found", 404),
        },
    )
    def api_update_group_subscription(group_id: str):
        """Update the subscription for a quota group.

        Args:
            group_id: Quota group identifier

        Request Body:
            subscriptionId: str - New subscription ID

        Returns:
            Updated group information.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas
        payload = get_json_payload()

        new_subscription_id = payload.get("subscriptionId")
        if not new_subscription_id:
            raise BadRequest("subscriptionId is required")

        # Verify subscription exists and get its type
        subscription = quota_service._repository.get_subscription(new_subscription_id)
        if not subscription:
            raise ValueError(f"Subscription not found: {new_subscription_id}")

        # Update the group with subscription and quota_type
        quota_service._repository.update_group_subscription(
            group_id, new_subscription_id, subscription.quota_type.value
        )

        # Return updated group
        group_dict = quota_service.get_quota_group(group_id)
        formatted_groups = _format_quota_groups_for_frontend([group_dict])
        formatted_group = formatted_groups[0] if formatted_groups else {}

        return api_success({
            "group": formatted_group,
            "message": "已切换订阅"
        })

    @app.put("/api/quotas/groups/<group_id>")
    @handle_route_errors(
        default_error_code="quota_group_update_error",
        exception_map={
            ValueError: ("group_not_found", 404),
        },
    )
    def api_update_quota_group(group_id: str):
        """Update quota group information.

        Args:
            group_id: Quota group identifier

        Request Body:
            groupName: str - Group name
            groupDesc: str - Group description
            subscriptionId: str - Subscription ID
            quotaLimitEnabled: bool - Whether quota limits are enabled
            daily: int - Daily limit
            weekly: int - Weekly limit
            monthly: int - Monthly limit
            validityEnabled: bool - Whether validity period is enabled
            validity: int | str - Validity days or 'custom'
            customExpiryDate: str - Custom expiry date (if validity is 'custom')

        Returns:
            Updated group information.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas
        payload = get_json_payload()

        # Get existing group
        group = quota_service._repository.get_quota_group(group_id)
        if not group:
            raise ValueError(f"Group not found: {group_id}")

        # Update group fields
        group.group_name = payload.get("groupName", group.group_name)
        group.group_desc = payload.get("groupDesc", group.group_desc)

        # Update subscription if changed
        new_subscription_id = payload.get("subscriptionId")
        if new_subscription_id and new_subscription_id != group.subscription_id:
            subscription = quota_service._repository.get_subscription(new_subscription_id)
            if not subscription:
                raise ValueError(f"Subscription not found: {new_subscription_id}")
            group.subscription_id = new_subscription_id
            group.quota_type = subscription.quota_type

        # Update quota limits
        group.quota_limit_enabled = payload.get("quotaLimitEnabled", False)
        group.daily_limit = int(payload.get("daily", 0))
        group.weekly_limit = int(payload.get("weekly", 0))
        group.monthly_limit = int(payload.get("monthly", 0))

        # Update expiry if validity is enabled
        if payload.get("validityEnabled"):
            validity = payload.get("validity")
            if validity == "custom" and payload.get("customExpiryDate"):
                group.validity_mode = "custom_date"
                group.expires_at = _normalize_custom_expiry(payload.get("customExpiryDate"))
                group.meta_json = {
                    **(group.meta_json or {}),
                    "customExpiryDate": payload.get("customExpiryDate"),
                }
            else:
                validity_days = _payload_validity_days({"validity": validity}, "validity", default=None)
                if validity_days is None:
                    raise ValueError("validity must be a number of days or custom with customExpiryDate.")
                group.validity_mode = "fixed_days"
                expires = datetime.now(timezone.utc) + timedelta(days=validity_days)
                group.expires_at = expires.isoformat()

        # Save changes
        quota_service._repository.update_quota_group(group)

        # Return updated group
        group_dict = quota_service.get_quota_group(group_id)
        formatted_groups = _format_quota_groups_for_frontend([group_dict])
        formatted_group = formatted_groups[0] if formatted_groups else {}

        return api_success({
            "group": formatted_group,
            "message": f"已更新配额分组「{group.group_name}」"
        })

    @app.post("/api/mock/quotas/renew")
    @app.post("/api/quotas/renew")
    @handle_route_errors(
        default_error_code="quota_renew_error",
        exception_map={
            ValueError: ("invalid_input", 400),
        },
    )
    def api_renew_quota():
        """Renew time card or recharge balance card.

        Request Body:
            renewType: str - Type of renewal (time/balance)
            optionId: str - Selected option ID
            targetId: str - Target group ID

        Returns:
            Transaction details with message.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas
        payload = get_json_payload()

        renew_type = payload.get("renewType", "time")
        option_id = payload.get("optionId", "")
        target_id = payload.get("targetId", "")

        if renew_type == "time":
            # Parse option
            days_map = {
                "renew-time-7": 7,
                "renew-time-30": 30,
                "renew-time-90": 90,
                "time_7": 7,
                "time_30": 30,
                "time_90": 90,
                "time_365": 365,
            }
            days = days_map.get(option_id, 30)

            # Parse price
            price_map = {
                "renew-time-7": 7.0,
                "renew-time-30": 29.0,
                "renew-time-90": 79.0,
                "time_7": 29.9,
                "time_30": 99.9,
                "time_90": 269.9,
                "time_365": 899.9,
            }
            amount = price_map.get(option_id, 99.9)

            transaction = quota_service.renew_subscription(target_id, option_id, days, amount)
        else:
            # Parse option for balance
            articles_map = {
                "renew-bal-100": 100,
                "renew-bal-500": 500,
                "balance_50": 50,
                "balance_200": 200,
                "balance_500": 500,
                "balance_2000": 2000,
            }
            articles = articles_map.get(option_id, 100)

            # Parse price
            price_map = {
                "renew-bal-100": 10.0,
                "renew-bal-500": 45.0,
                "balance_50": 19.9,
                "balance_200": 69.9,
                "balance_500": 149.9,
                "balance_2000": 499.9,
            }
            amount = price_map.get(option_id, 19.9)

            transaction = quota_service.recharge_subscription(target_id, option_id, articles, amount)

        return api_success({
            "message": "续期/充值成功",
            "transaction": transaction.to_dict(),
        })

    @app.get("/api/quotas/subscriptions")
    @handle_route_errors(
        default_error_code="quota_subscriptions_error",
    )
    def api_list_subscriptions():
        """List subscriptions with optional filtering.

        Query Parameters:
            status: Filter by status (active, warning, expired, disabled)
            type: Filter by quota type (time, balance)

        Returns:
            List of subscriptions with enhanced information.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas

        status_filter = request.args.get("status")
        type_filter = request.args.get("type")

        # Convert string filters to enums
        status = None
        if status_filter and status_filter != "all":
            try:
                status = SubscriptionStatus(status_filter)
            except ValueError:
                raise BadRequest(f"Invalid status: {status_filter}")

        subscriptions = quota_service.list_subscriptions(status=status)
        formatted_subscriptions = _format_subscriptions_for_frontend(subscriptions)

        # Filter by type if specified
        if type_filter and type_filter != "all":
            formatted_subscriptions = [s for s in formatted_subscriptions if s.get("quotaType") == type_filter]

        return api_success({"subscriptions": formatted_subscriptions, "total": len(formatted_subscriptions)})

    @app.get("/api/quotas/subscriptions/<subscription_id>/details")
    @handle_route_errors(
        default_error_code="subscription_details_error",
        exception_map={
            ValueError: ("subscription_not_found", 404),
        },
    )
    def api_get_subscription_details(subscription_id: str):
        """Get detailed subscription information including usage stats.

        Args:
            subscription_id: Subscription identifier

        Returns:
            Complete subscription details with:
            - Basic info (editable name)
            - Associated quota groups with usage stats
            - Usage records (articles, platforms, accounts, URLs)
        """
        services = get_services()
        quota_service: QuotaService = services.quotas

        details = quota_service.get_subscription_details(subscription_id)
        return api_success(details)

    @app.put("/api/quotas/subscriptions/<subscription_id>/name")
    @handle_route_errors(
        default_error_code="subscription_update_error",
        exception_map={
            ValueError: ("subscription_not_found", 404),
        },
    )
    def api_update_subscription_name(subscription_id: str):
        """Update subscription name.

        Args:
            subscription_id: Subscription identifier

        Request Body:
            name: New subscription name

        Returns:
            Updated subscription info.
        """
        services = get_services()
        quota_service: QuotaService = services.quotas
        payload = get_json_payload()

        new_name = payload.get("name", "").strip()
        if not new_name:
            raise BadRequest("Subscription name cannot be empty")

        subscription = quota_service.update_subscription_name(subscription_id, new_name)
        return api_success(subscription)

    @app.get("/api/quotas/usage")
    def api_get_usage_history():
        """Get quota usage history - returns 501.

        This endpoint is reserved for future implementation.

        Query Parameters:
            groupId: Filter by group ID (optional)
            accountId: Filter by account ID (optional)
            limit: Maximum number of records (default: 50)

        Returns:
            501 - Not yet implemented
        """
        return api_error(
            "Quota usage history API is not yet implemented.",
            status_code=501,
            code="not_implemented"
        )

    # =============================================================================
    # Reserved Base Route - Returns 501 for unimplemented operations
    # =============================================================================

    @app.route("/api/quotas", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    def api_quota_not_implemented():
        """Reserved base route for quota management - returns 501.

        This route catches requests to /api/quotas without a sub-path.
        Use specific endpoints like /api/quotas/page-data or /api/quotas/groups.
        """
        return api_error(
            "Quota management base API is not yet implemented. "
            "Use /api/quotas/page-data, /api/quotas/groups, or /api/quotas/renew.",
            status_code=501,
            code="not_implemented"
        )

    @app.route("/api/quotas/<quota_id>", methods=["GET", "PUT", "DELETE"])
    def api_quota_by_id_not_implemented(quota_id: str):
        """Reserved quota-by-ID routes - returns 501.

        These routes are reserved for future quota management operations.
        """
        return api_error(
            f"Quota-by-ID operations for '{quota_id}' are not yet implemented. "
            "Use /api/quotas/groups/<id> for group management.",
            status_code=501,
            code="not_implemented"
        )


# Helper functions

def _format_quota_groups_for_frontend(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Format quota groups for frontend consumption."""
    formatted = []
    for group in groups:
        quota_type = group.get("quota_type", "time")
        is_time = quota_type == "time"
        progress_percent = group.get("progress_percent", 0)
        status = group.get("status", "active")
        subscription_id = group.get("subscription_id", "")

        # 先格式化账号列表，过滤无效账号
        formatted_accounts = _format_accounts_for_group(group.get("accounts", []))

        formatted_group = {
            "id": group.get("group_id", ""),
            "name": group.get("group_name", ""),
            "description": group.get("group_desc", ""),
            "quotaType": quota_type,
            "quotaTypeLabel": group.get("quota_type_label", "时长卡"),
            "subscriptionId": subscription_id,
            "subscriptionName": group.get("subscription_name", ""),
            "icon": "clock" if is_time else "document",
            "tone": group.get("tone", "cyan" if is_time else "green"),
            "status": status,
            "statusLabel": _get_status_label(status),
            "statusTone": _get_status_tone(status),
            "totalLimit": "150",  # Default placeholder
            "remainingValue": group.get("remaining_value", "--"),
            "remainingHint": group.get("remaining_hint", ""),
            "progressPercent": progress_percent,
            "progressText": f"已用 {progress_percent}%",
            "progressTone": "yellow" if progress_percent > 80 else ("cyan" if is_time else "green"),
            "expiryDate": group.get("expires_at", ""),
            "expiryLabel": _get_expiry_label(group.get("expires_at")),
            "accounts": formatted_accounts,
            "extraAccountCount": max(0, len(formatted_accounts) - 3),
            "totalAccounts": len(formatted_accounts),
            "warningLevel": _get_warning_level(group),
            "warningLevelTone": _get_warning_level_tone(group),
            # Quota limit fields for editing
            "quotaLimitEnabled": group.get("quota_limit_enabled", False),
            "dailyLimit": group.get("daily_limit", 0),
            "weeklyLimit": group.get("weekly_limit", 0),
            "monthlyLimit": group.get("monthly_limit", 0),
            "quickAction": {
                "type": "renew" if is_time else "recharge",
                "label": "续期" if is_time else "充值",
                "tone": "cyan" if is_time else "green"
            },
            "menuActions": [
                {"label": "查看详情", "tone": "default"},
                {"label": "编辑分组", "tone": "default"},
                {"label": "删除分组", "tone": "red"}
            ]
        }
        formatted.append(formatted_group)
    return formatted


def _format_accounts_for_group(accounts: list) -> list[dict[str, Any]]:
    """Format accounts associated with a quota group.

    Only returns accounts with valid names (not empty or placeholder values).
    """
    formatted = []
    for account in accounts:
        # 检查账号是否有有效的名称（非空且不是占位符）
        name = account.get("account_name", "")
        if not name or name in ("未命名", "未知"):
            continue  # 跳过无效账号

        formatted.append({
            "id": account.get("account_id", ""),
            "name": name,
            "platform": account.get("platform_name", "未知平台"),
            "avatar": name[0] if name else "?",
            "tone": "green",
        })

        if len(formatted) >= 3:  # Only show first 3 valid accounts
            break

    return formatted


def _format_subscriptions_for_frontend(subscriptions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Format subscriptions for frontend consumption.

    Only returns valid subscriptions (is_valid=True).
    """
    from datetime import datetime, timezone, timedelta

    formatted = []
    for sub in subscriptions:
        # Skip invalid subscriptions
        if not sub.get("is_valid", True):
            continue

        quota_type = sub.get("quota_type", "time")
        is_time = quota_type == "time"
        progress_percent = sub.get("progress_percent", 0)
        remaining_value = sub.get("remaining_value", 0)
        remaining_display = f"{remaining_value} 天" if is_time else f"{remaining_value} 篇"
        used = sub.get('used_quota', 0)
        total = sub.get('total_quota', 0)

        # 计算每日限额（假设时长卡每日限额 = 总篇数 / 有效期天数）
        daily_limit = sub.get("daily_limit", 0)
        today_used = sub.get("today_used", 0)

        # 时长卡今日进度
        if is_time and daily_limit > 0:
            today_percent = min(100, int((today_used / daily_limit) * 100))
        else:
            today_percent = 0

        # 计算距离下一次重置的时间（基于卡片创建时间）
        reset_hint = "长期有效"
        if is_time:
            created_at_str = sub.get("created_at")
            if created_at_str:
                try:
                    created_at = datetime.fromisoformat(created_at_str)
                    now = datetime.now(timezone.utc)
                    # 计算下一次重置时间：创建时间 + 24小时的整数倍，且大于当前时间
                    hours_since_created = (now - created_at).total_seconds() / 3600
                    periods_passed = int(hours_since_created // 24)
                    next_reset = created_at + timedelta(hours=24 * (periods_passed + 1))
                    time_to_reset = next_reset - now
                    hours = int(time_to_reset.total_seconds() // 3600)
                    minutes = int((time_to_reset.total_seconds() % 3600) // 60)
                    reset_hint = f"下次重置: {hours}h {minutes}m"
                except (ValueError, TypeError):
                    reset_hint = "下次重置: --"

        formatted_sub = {
            "id": sub.get("subscription_id", ""),
            "name": sub.get("subscription_name", "未命名订阅"),
            "type": quota_type,
            "typeLabel": sub.get("type_label", "时长卡" if is_time else "余额卡"),
            "tone": sub.get("tone", "cyan" if is_time else "green"),
            "statusLabel": "生效中",
            "statusTone": "green",
            "remainingLabel": "剩余天数" if is_time else "剩余篇数",
            "remainingValue": remaining_display,
            # 进度区域：今日已用 / 每日限额（时长卡）或 已用 / 总量（余额卡）
            "metricLabel": "今日已用 / 每日限额" if is_time else "已用 / 总量",
            "metricValue": f"{today_used} / {daily_limit} 篇" if is_time else f"{used} / {total} 篇",
            "progressPercent": today_percent if is_time else progress_percent,
            "progressTone": "yellow" if (today_percent if is_time else progress_percent) > 80 else ("cyan" if is_time else "green"),
            "progressLeftText": f"{today_percent if is_time else progress_percent}% 已用",
            "progressRightText": f"{daily_limit - today_used} 篇剩余" if is_time else f"{total - used} 篇剩余",
            # 底部信息
            "footerHint": reset_hint,
            "footerActionLabel": "详情 →",
            "footerActionType": "detail",
            # 用于客户端实时更新重置时间
            "createdAt": sub.get("created_at"),
        }
        formatted.append(formatted_sub)
    return formatted


def _build_overview_cards(overview: dict, groups: list) -> list[dict[str, Any]]:
    """Build overview cards from statistics.

    Returns 3 cards matching the reference template:
    1. 总配额组 - with details breakdown
    2. 时长卡总量 - with progress bar
    3. 余额卡总量 - with progress bar
    """
    time_groups = overview.get("time_groups", 0)
    balance_groups = overview.get("balance_groups", 0)
    total_groups = overview.get("total_groups", 0)

    # Time card statistics
    time_card_count = overview.get("time_card_count", 0)
    max_time_remaining = overview.get("max_time_remaining", 0)  # 最长剩余天数
    avg_time_remaining = overview.get("avg_time_remaining", 0)
    total_daily_limit = overview.get("total_daily_limit", 0)  # 每日可发布篇数总和
    today_published = overview.get("today_published", 0)  # 今日已发布篇数

    # Balance card statistics
    balance_card_count = overview.get("balance_card_count", 0)
    total_balance_articles = overview.get("total_balance_articles", 0)
    total_balance_used = overview.get("total_balance_used", 0)
    total_balance = overview.get("total_balance", 0)
    balance_used_percent = overview.get("balance_used_percent", 0)
    avg_balance_remaining = overview.get("avg_balance_remaining", 0)

    active_subscriptions = overview.get("active_subscriptions", 0)
    expiring_count = overview.get("alert_count", 0)

    # Time card progress: 今日已发布篇数 / 每日可发布篇数总和
    if total_daily_limit > 0:
        time_progress_percent = min(100, int((today_published / total_daily_limit) * 100))
    else:
        time_progress_percent = 0

    return [
        {
            "id": "group_total",
            "title": "总配额组",
            "value": str(total_groups),
            "icon": "bolt",
            "tone": "purple",
            "sideLabel": "关联账号",
            "sideValue": str(active_subscriptions),
            "details": [
                {"label": "时长卡", "value": f"{time_groups} 组", "tone": "cyan"},
                {"label": "余额卡", "value": f"{balance_groups} 组", "tone": "green"},
            ]
        },
        {
            "id": "time_card_total",
            "title": "时长卡总量",
            "value": f"{max_time_remaining} 天",
            "icon": "clock",
            "tone": "cyan",
            "sideLabel": "即将到期",
            "sideValue": f"{expiring_count} 组",
            "progressPercent": time_progress_percent,
            "progressLeftText": f"每日共 {total_daily_limit} 篇",
            "progressRightText": f"{time_progress_percent}% 已用"
        },
        {
            "id": "balance_card_total",
            "title": "余额卡总量",
            "value": f"{total_balance_articles:,} 篇",
            "icon": "document",
            "tone": "green",
            "sideLabel": "本月消耗",
            "sideValue": f"{total_balance_used} 篇",
            "progressPercent": balance_used_percent,
            "progressLeftText": f"平均剩余 {avg_balance_remaining} 篇",
            "progressRightText": f"{balance_used_percent}% 已用"
        }
    ]


def _build_strategy_config() -> dict[str, Any]:
    """Build strategy configuration."""
    return {
        "allocation": {
            "title": "智能分配策略",
            "iconTone": "purple",
            "enabled": True,
            "items": [
                {
                    "title": "自动分配额度",
                    "description": "根据账号使用情况自动调整配额分配",
                    "enabled": True
                },
                {
                    "title": "平台优先级分配",
                    "description": "优先为高价值平台分配更多额度",
                    "enabled": True,
                    "mappings": [
                        {"label": "微信公众号", "value": "40%", "percent": 40, "tone": "green"},
                        {"label": "知乎专栏", "value": "30%", "percent": 30, "tone": "blue"}
                    ]
                }
            ]
        },
        "warnings": {
            "title": "预警规则配置",
            "iconTone": "yellow",
            "resetLabel": "重置为默认值",
            "saveLabel": "保存策略配置",
            "groups": [
                {
                    "tone": "cyan",
                    "title": "时长卡预警",
                    "rules": [
                        {"label": "剩余额度低于", "selected": "20%", "options": ["10%", "20%", "30%"]},
                        {"label": "即将过期提醒", "selected": "7天前", "options": ["3天前", "7天前", "15天前"]}
                    ]
                },
                {
                    "tone": "green",
                    "title": "余额卡预警",
                    "rules": [
                        {"label": "余额低于", "selected": "50篇", "options": ["30篇", "50篇", "100篇"]}
                    ]
                }
            ],
            "notifyChannels": [
                {"icon": "bell", "label": "系统通知", "enabled": True},
                {"icon": "mail", "label": "邮件提醒", "enabled": False}
            ]
        }
    }


def _build_create_modal_config(subscriptions: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Build create modal configuration.

    Args:
        subscriptions: List of valid subscriptions from database to populate subscription options.
    """
    # Build subscription options from database if available
    if subscriptions:
        subscription_options = []
        for sub in subscriptions:
            quota_type = sub.get("quota_type", "time")
            is_time = quota_type == "time"

            # Build description based on subscription type
            if is_time:
                remaining = sub.get("remaining_value", "--")
                desc = f"剩余 {remaining}"
            else:
                remaining = sub.get("remaining_quota", 0)
                total = sub.get("total_quota", 0)
                desc = f"{remaining} / {total} 篇剩余"

            subscription_options.append({
                "id": sub.get("subscription_id", ""),
                "name": sub.get("subscription_name", "未命名订阅"),
                "type": quota_type,
                "typeLabel": "时长卡" if is_time else "余额卡",
                "description": desc,
                "tone": "cyan" if is_time else "green"
            })
    else:
        # Fallback to empty list if no subscriptions available
        subscription_options = []

    return {
        "title": "创建配额分组",
        "subtitle": "填写分组信息并选择订阅套餐",
        "groupNameLabel": "分组名称",
        "groupNamePlaceholder": "例如：公众号日常发布组",
        "groupDescLabel": "分组描述",
        "groupDescPlaceholder": "简要描述该分组的用途",
        "subscriptionLabel": "选择订阅",
        "accountLabel": "关联账号",
        "accountSearchPlaceholder": "搜索账号名称或平台",
        "selectedAccountsLabel": "已选择",
        "selectedAccountsEmptyText": "暂无关联账号，请搜索添加",
        "quotaLimitLabel": "配额限制",
        "quotaLimitEnabledLabel": "启用限制",
        "quotaLimitHint": "设置为 0 表示该维度不限制发布数量",
        "validityLabel": "有效期",
        "validityEnabledLabel": "设置有效期",
        "expiryNoticeTitle": "有效期说明：",
        "expiryNoticeBody": "选择预设天数后，配额将在指定天数后过期。选择自定义日期可精确设置过期时间。",
        "cancelLabel": "取消",
        "submitLabel": "创建分组",
        "subscriptionOptions": subscription_options,
        "accountOptions": [
            {"id": "acc_001", "name": "示例账号", "platform": "微信公众号", "avatar": "示", "tone": "purple"}
        ],
        "defaultQuotaLimit": {"enabled": False, "daily": 0, "weekly": 0, "monthly": 0},
        "defaultValidity": {"enabled": False, "value": 30},
        "validityOptions": [
            {"value": 7, "label": "7天", "description": "短期试用"},
            {"value": 30, "label": "30天", "description": "标准月卡"},
            {"value": 90, "label": "90天", "description": "季度优惠"},
            {"value": "custom", "label": "自定义", "description": "精确设置"}
        ]
    }


def _build_renew_modal_config() -> dict[str, Any]:
    """Build renew modal configuration."""
    return {
        "cancelLabel": "取消",
        "confirmLabel": "确认续期",
        "time": {
            "title": "时长卡续期",
            "description": "选择续期时长以延长配额有效期",
            "options": [
                {"id": "renew-time-7", "label": "延长7天", "price": "¥7"},
                {"id": "renew-time-30", "label": "延长30天", "price": "¥29"}
            ]
        },
        "balance": {
            "title": "余额卡充值",
            "description": "选择充值套餐以增加配额余额",
            "options": [
                {"id": "renew-bal-100", "label": "充值100篇", "price": "¥10"},
                {"id": "renew-bal-500", "label": "充值500篇", "price": "¥45"}
            ]
        }
    }


def _get_status_label(status: str) -> str:
    """Get display label for status."""
    labels = {
        "active": "生效中",
        "warning": "预警中",
        "expiring": "即将过期",
        "expired": "已过期",
        "disabled": "已停用",
        "suspended": "已停用",
    }
    return labels.get(status, "未知")


def _get_status_tone(status: str) -> str:
    """Get tone color for status."""
    tones = {
        "active": "green",
        "warning": "yellow",
        "expiring": "yellow",
        "expired": "gray",
        "disabled": "gray",
        "suspended": "gray",
    }
    return tones.get(status, "gray")


def _get_expiry_label(expiry_date: str | None) -> str:
    """Get expiry label from date string."""
    if not expiry_date:
        return "长期有效"
    try:
        from datetime import datetime, timezone
        expiry = datetime.fromisoformat(expiry_date)
        remaining = (expiry - datetime.now(timezone.utc)).days
        if remaining > 0:
            return f"{remaining}天后过期"
        return "已过期"
    except Exception:
        return "无法解析"


def _get_warning_level(group: dict) -> str:
    """Get warning level for a group."""
    status = group.get("status", "active")
    if status == "warning":
        return "warning"
    if status == "expiring":
        return "warning"
    return "normal"


def _get_warning_level_tone(group: dict) -> str:
    """Get warning level tone for a group."""
    status = group.get("status", "active")
    if status == "warning":
        return "yellow"
    if status == "expiring":
        return "yellow"
    return "green"
