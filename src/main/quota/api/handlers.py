"""Quota management API handlers."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
from typing import Any

from flask import Blueprint, jsonify, request

from src.main.config.service import ConfigService
from src.main.quota.models import QuotaType, QuotaStatus, SubscriptionStatus, utc_now_iso
from src.main.quota.service import QuotaService


def create_quota_blueprint() -> Blueprint:
    """Create Flask blueprint for quota management API."""
    blueprint = Blueprint("quotas", __name__, url_prefix="/api/quotas")
    quota_service = QuotaService()
    config_service = ConfigService()

    @blueprint.get("/page-data")
    def get_page_data():
        """Get complete page data for quota management interface."""
        try:
            # Get overview statistics
            overview = quota_service.get_overview_statistics()

            # Get quota groups with enhanced information
            quota_groups = quota_service.list_quota_groups()

            # Get subscriptions
            subscriptions = quota_service.list_subscriptions()

            # Get global configuration for defaults
            global_config = config_service.get_global_config()

            return jsonify({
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
                "overviewCards": [
                    {
                        "id": "group_total",
                        "icon": "bolt",
                        "tone": "purple",
                        "title": "总配额组",
                        "value": str(overview["total_groups"]),
                        "sideLabel": "关联账号",
                        "sideValue": str(sum(len(g.get("accounts", [])) for g in quota_groups)),
                        "details": [
                            {"label": "时长卡", "value": f"{overview['time_groups']} 组", "tone": "cyan"},
                            {"label": "余额卡", "value": f"{overview['balance_groups']} 组", "tone": "green"},
                        ],
                    },
                    {
                        "id": "time_total",
                        "icon": "clock",
                        "tone": "cyan",
                        "title": "时长卡总量",
                        "value": f"{overview['total_time_days']} 天",
                        "sideLabel": "即将到期",
                        "sideValue": "0 组",
                        "progressPercent": min(100, int(overview['total_time_days'] / 365 * 100)) if overview['total_time_days'] > 0 else 0,
                        "progressTone": "cyan",
                        "progressLeftText": f"平均剩余 {overview['total_time_days'] // max(overview['time_groups'], 1)} 天" if overview['time_groups'] > 0 else "0 天",
                        "progressRightText": f"{min(100, int(overview['total_time_days'] / 365 * 100))}% 已用" if overview['total_time_days'] > 0 else "0% 已用",
                    },
                    {
                        "id": "balance_total",
                        "icon": "document",
                        "tone": "green",
                        "title": "余额卡总量",
                        "value": f"{overview['total_balance_articles']:,} 篇",
                        "sideLabel": "本月消耗",
                        "sideValue": "0 篇",
                        "progressPercent": 0,
                        "progressTone": "green",
                        "progressLeftText": "平均剩余",
                        "progressRightText": "0% 已用",
                    },
                ],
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
                    ],
                },
                "quotaGroups": quota_groups,
                "subscriptions": {
                    "title": "我的订阅",
                    "subtitle": f"共 {len(subscriptions)} 个有效订阅，左右滑动查看更多",
                    "items": subscriptions,
                },
                "strategyConfig": {
                    "allocation": {
                        "title": "智能分配策略",
                        "iconTone": "purple",
                        "enabled": global_config.get("quota_management", {}).get("strategy", {}).get("allocation_enabled", True),
                        "items": [
                            {
                                "title": "优先级自动分配",
                                "description": "根据账号优先级自动选择配额分组",
                                "enabled": True,
                            },
                            {
                                "title": "负载均衡",
                                "description": "平均分配同一优先级账号的配额消耗",
                                "enabled": global_config.get("quota_management", {}).get("strategy", {}).get("load_balance_enabled", True),
                            },
                        ],
                    },
                },
                "createModal": {
                    "title": "创建配额分组",
                    "subtitle": "配置新的配额分组并关联账号",
                    "groupNameLabel": "分组名称",
                    "groupNamePlaceholder": "输入配额分组名称",
                    "groupDescLabel": "分组描述",
                    "groupDescPlaceholder": "描述该分组的用途和特点",
                    "subscriptionLabel": "选择订阅",
                    "accountLabel": "关联账号",
                    "cancelLabel": "取消",
                    "submitLabel": "创建分组",
                },
                "renewModal": {
                    "cancelLabel": "取消",
                    "confirmLabel": "确认支付",
                    "time": {
                        "title": "续期时长卡",
                        "description": "延长配额分组的有效期",
                        "options": [
                            {"id": "time_7", "label": "7 天", "price": "¥ 29.9"},
                            {"id": "time_30", "label": "30 天", "price": "¥ 99.9"},
                            {"id": "time_90", "label": "90 天", "price": "¥ 269.9"},
                            {"id": "time_365", "label": "365 天", "price": "¥ 899.9"},
                        ],
                    },
                    "balance": {
                        "title": "充值余额卡",
                        "description": "增加配额分组的可用篇数",
                        "options": [
                            {"id": "balance_50", "label": "50 篇", "price": "¥ 19.9"},
                            {"id": "balance_200", "label": "200 篇", "price": "¥ 69.9"},
                            {"id": "balance_500", "label": "500 篇", "price": "¥ 149.9"},
                            {"id": "balance_2000", "label": "2000 篇", "price": "¥ 499.9"},
                        ],
                    },
                },
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @blueprint.post("/groups")
    def create_group():
        """Create a new quota group."""
        try:
            payload = request.get_json(silent=True) or {}

            # Determine quota type
            quota_type_str = payload.get("quotaType", "time")
            quota_type = QuotaType.TIME if quota_type_str == "time" else QuotaType.BALANCE

            # Create subscription if not provided
            subscription_id = payload.get("subscriptionId")
            if not subscription_id:
                subscription = quota_service.create_subscription(
                    plan_code="default",
                    subscription_name=payload.get("groupName", "未命名配额"),
                    quota_type=quota_type,
                    total_quota=int(payload.get("totalQuota", 150)),
                    valid_days=int(payload.get("validityDays", 30)) if quota_type == QuotaType.TIME else None,
                )
                subscription_id = subscription.subscription_id

            # Create quota group
            group = quota_service.create_quota_group(
                group_name=payload.get("groupName", "未命名配额"),
                group_desc=payload.get("groupDesc", ""),
                quota_type=quota_type,
                subscription_id=subscription_id,
                daily_limit=int(payload.get("dailyLimit", 0)),
                weekly_limit=int(payload.get("weeklyLimit", 0)),
                monthly_limit=int(payload.get("monthlyLimit", 0)),
                expires_after_days=int(payload.get("validityDays", 30)) if quota_type == QuotaType.TIME else None,
            )

            # Add selected accounts
            selected_account_ids = payload.get("selectedAccountIds", [])
            for account_id in selected_account_ids:
                quota_service.add_account_to_group(group.group_id, account_id)

            # Return created group
            group_dict = quota_service.get_quota_group(group.group_id)
            group_dict["message"] = f'已创建配额分组"{group.group_name}"'

            return jsonify(group_dict), 201

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @blueprint.get("/groups/<group_id>")
    def get_group(group_id: str):
        """Get quota group details."""
        try:
            group_dict = quota_service.get_quota_group(group_id)
            return jsonify(group_dict)
        except ValueError as e:
            return jsonify({"error": str(e)}), 404
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @blueprint.delete("/groups/<group_id>")
    def delete_group(group_id: str):
        """Delete a quota group."""
        try:
            quota_service._repository.delete_quota_group(group_id)
            return jsonify({"message": f"已删除配额分组 {group_id}"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @blueprint.post("/renew")
    def renew_subscription():
        """Renew or recharge a subscription."""
        try:
            payload = request.get_json(silent=True) or {}
            renew_type = payload.get("renewType", "time")
            option_id = payload.get("optionId", "")
            target_id = payload.get("targetId", "")

            if renew_type == "time":
                # Parse option
                days_map = {
                    "time_7": 7,
                    "time_30": 30,
                    "time_90": 90,
                    "time_365": 365,
                }
                days = days_map.get(option_id, 30)

                # Parse price
                price_map = {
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
                    "balance_50": 50,
                    "balance_200": 200,
                    "balance_500": 500,
                    "balance_2000": 2000,
                }
                articles = articles_map.get(option_id, 50)

                # Parse price
                price_map = {
                    "balance_50": 19.9,
                    "balance_200": 69.9,
                    "balance_500": 149.9,
                    "balance_2000": 499.9,
                }
                amount = price_map.get(option_id, 19.9)

                transaction = quota_service.recharge_subscription(target_id, option_id, articles, amount)

            return jsonify({
                "message": "续期/充值成功",
                "transaction": transaction.to_dict(),
            })

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @blueprint.post("/consume")
    def consume_quota():
        """Consume quota for a publish operation."""
        try:
            payload = request.get_json(silent=True) or {}
            group_id = payload.get("groupId", "")
            account_id = payload.get("accountId", "")
            target_id = payload.get("targetId", "")
            amount = int(payload.get("amount", 1))
            remark = payload.get("remark", "")

            usage = quota_service.consume_quota(
                group_id=group_id,
                account_id=account_id,
                target_type="publish_task",
                target_id=target_id,
                amount=amount,
                remark=remark,
            )

            return jsonify({
                "message": "配额消耗成功",
                "usage": usage.to_dict(),
            })

        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @blueprint.get("/usage")
    def get_usage_history():
        """Get quota usage history."""
        try:
            group_id = request.args.get("groupId")
            account_id = request.args.get("accountId")
            limit = int(request.args.get("limit", 50))

            history = quota_service.get_usage_history(group_id, account_id, limit)
            return jsonify({"history": history})

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    return blueprint
