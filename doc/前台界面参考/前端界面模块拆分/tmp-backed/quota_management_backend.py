from __future__ import annotations

from copy import deepcopy
from datetime import datetime

from flask import jsonify, request


def _build_quota_management_page_data() -> dict:
    """配额管理页的整页 mock 数据。

    注意：
    1. 实际接口返回的是纯 JSON，不能包含注释。
    2. 如果你想看带中文注释的结构说明，请查看同目录下的
       `quota_management_page_data.jsonc`。
    """

    return {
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
                {"tone": "cyan", "label": "4 个时长卡分组", "pulse": True},
                {"tone": "green", "label": "3 个余额卡分组", "pulse": True},
                {"tone": "yellow", "label": "2 个预警", "pulse": True},
            ]
        },
        "overviewCards": [
            {
                "id": "group_total",
                "icon": "bolt",
                "tone": "purple",
                "title": "总配额组",
                "value": "3",
                "sideLabel": "关联账号",
                "sideValue": "25",
                "details": [
                    {"label": "时长卡", "value": "2 组", "tone": "cyan"},
                    {"label": "余额卡", "value": "1 组", "tone": "green"},
                ],
            },
            {
                "id": "time_total",
                "icon": "clock",
                "tone": "cyan",
                "title": "时长卡总量",
                "value": "245 天",
                "sideLabel": "即将到期",
                "sideValue": "1 组",
                "progressPercent": 68,
                "progressTone": "cyan",
                "progressLeftText": "平均剩余 61 天", # 时长卡总时间 / 卡数
                "progressRightText": "68% 已用",
            },
            {
                "id": "balance_total",
                "icon": "document",
                "tone": "green",
                "title": "余额卡总量",
                "value": "1,850 篇",
                "sideLabel": "本月消耗",
                "sideValue": "342 篇",
                "progressPercent": 45,
                "progressTone": "green",
                "progressLeftText": "平均剩余 617 篇",
                "progressRightText": "45% 已用",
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
        "quotaGroups": [
            {
                "id": "quota_time_pro_a",
                "name": "专业版时长卡 A",
                "description": "企业级发布配额，支持多平台",
                "quotaType": "time",
                "quotaTypeLabel": "时长卡",
                "icon": "clock",
                "tone": "cyan",
                "remainingValue": "45 天",
                "remainingHint": "2026-04-15 到期",
                "progressPercent": 55,
                "progressText": "已用 55%",
                "progressTone": "cyan",
                "accounts": [
                    {"id": "acc_001", "avatar": "技", "tone": "purple"},
                    {"id": "acc_002", "avatar": "程", "tone": "cyan"},
                    {"id": "acc_003", "avatar": "运", "tone": "green"},
                ],
                "extraAccountCount": 2,
                "status": "active",
                "statusLabel": "生效中",
                "statusTone": "green",
                "quickAction": {"type": "renew", "label": "续期", "tone": "cyan"},
                "menuActions": [
                    {"label": "查看详情", "tone": "default"},
                    {"label": "调整额度", "tone": "default"},
                    {"label": "管理账号", "tone": "default"},
                    {"label": "删除分组", "tone": "red"},
                ],
            },
            {
                "id": "quota_balance_basic",
                "name": "基础版余额卡",
                "description": "按篇计费，适合低频发布",
                "quotaType": "balance",
                "quotaTypeLabel": "余额卡",
                "icon": "document",
                "tone": "green",
                "remainingValue": "12 篇",
                "remainingHint": "⚠️ 低于预警阈值",
                "progressPercent": 92,
                "progressText": "已用 92%",
                "progressTone": "red",
                "accounts": [
                    {"id": "acc_004", "avatar": "代", "tone": "orange"},
                    {"id": "acc_005", "avatar": "闲", "tone": "pink"},
                ],
                "extraAccountCount": 0,
                "status": "warning",
                "statusLabel": "预警中",
                "statusTone": "yellow",
                "quickAction": {"type": "recharge", "label": "充值", "tone": "green"},
                "menuActions": [
                    {"label": "查看详情", "tone": "default"},
                    {"label": "调整额度", "tone": "default"},
                    {"label": "管理账号", "tone": "default"},
                    {"label": "删除分组", "tone": "red"},
                ],
            },
            {
                "id": "quota_time_trial",
                "name": "试用版时长卡",
                "description": "7 天免费试用",
                "quotaType": "time",
                "quotaTypeLabel": "时长卡",
                "icon": "clock",
                "tone": "yellow",
                "remainingValue": "2 天",
                "remainingHint": "⚠️ 即将到期",
                "progressPercent": 85,
                "progressText": "已用 85%",
                "progressTone": "yellow",
                "accounts": [
                    {"id": "acc_006", "avatar": "测", "tone": "purple"},
                ],
                "extraAccountCount": 0,
                "status": "expiring",
                "statusLabel": "即将到期",
                "statusTone": "yellow",
                "quickAction": {"type": "renew", "label": "升级", "tone": "yellow"},
                "menuActions": [
                    {"label": "查看详情", "tone": "default"},
                    {"label": "调整额度", "tone": "default"},
                    {"label": "管理账号", "tone": "default"},
                    {"label": "删除分组", "tone": "red"},
                ],
            },            {
                "id": "quota_time_trial",
                "name": "试用版时长卡",
                "description": "7 天免费试用",
                "quotaType": "time",
                "quotaTypeLabel": "时长卡",
                "icon": "clock",
                "tone": "yellow",
                "remainingValue": "2 天",
                "remainingHint": "⚠️ 即将到期",
                "progressPercent": 85,
                "progressText": "已用 85%",
                "progressTone": "yellow",
                "accounts": [
                    {"id": "acc_006", "avatar": "测", "tone": "purple"},
                ],
                "extraAccountCount": 0,
                "status": "expiring",
                "statusLabel": "即将到期",
                "statusTone": "yellow",
                "quickAction": {"type": "renew", "label": "升级", "tone": "yellow"},
                "menuActions": [
                    {"label": "查看详情", "tone": "default"},
                    {"label": "调整额度", "tone": "default"},
                    {"label": "管理账号", "tone": "default"},
                    {"label": "删除分组", "tone": "red"},
                ],
            },            {
                "id": "quota_time_trial",
                "name": "试用版时长卡",
                "description": "7 天免费试用",
                "quotaType": "time",
                "quotaTypeLabel": "时长卡",
                "icon": "clock",
                "tone": "yellow",
                "remainingValue": "2 天",
                "remainingHint": "⚠️ 即将到期",
                "progressPercent": 85,
                "progressText": "已用 85%",
                "progressTone": "yellow",
                "accounts": [
                    {"id": "acc_006", "avatar": "测", "tone": "purple"},
                ],
                "extraAccountCount": 0,
                "status": "expiring",
                "statusLabel": "即将到期",
                "statusTone": "yellow",
                "quickAction": {"type": "renew", "label": "升级", "tone": "yellow"},
                "menuActions": [
                    {"label": "查看详情", "tone": "default"},
                    {"label": "调整额度", "tone": "default"},
                    {"label": "管理账号", "tone": "default"},
                    {"label": "删除分组", "tone": "red"},
                ],
            },            {
                "id": "quota_time_trial",
                "name": "试用版时长卡",
                "description": "7 天免费试用",
                "quotaType": "time",
                "quotaTypeLabel": "时长卡",
                "icon": "clock",
                "tone": "yellow",
                "remainingValue": "2 天",
                "remainingHint": "⚠️ 即将到期",
                "progressPercent": 85,
                "progressText": "已用 85%",
                "progressTone": "yellow",
                "accounts": [
                    {"id": "acc_006", "avatar": "测", "tone": "purple"},
                ],
                "extraAccountCount": 0,
                "status": "expiring",
                "statusLabel": "即将到期",
                "statusTone": "yellow",
                "quickAction": {"type": "renew", "label": "升级", "tone": "yellow"},
                "menuActions": [
                    {"label": "查看详情", "tone": "default"},
                    {"label": "调整额度", "tone": "default"},
                    {"label": "管理账号", "tone": "default"},
                    {"label": "删除分组", "tone": "red"},
                ],
            },            {
                "id": "quota_time_trial",
                "name": "试用版时长卡",
                "description": "7 天免费试用",
                "quotaType": "time",
                "quotaTypeLabel": "时长卡",
                "icon": "clock",
                "tone": "yellow",
                "remainingValue": "2 天",
                "remainingHint": "⚠️ 即将到期",
                "progressPercent": 85,
                "progressText": "已用 85%",
                "progressTone": "yellow",
                "accounts": [
                    {"id": "acc_006", "avatar": "测", "tone": "purple"},
                ],
                "extraAccountCount": 0,
                "status": "expiring",
                "statusLabel": "即将到期",
                "statusTone": "yellow",
                "quickAction": {"type": "renew", "label": "升级", "tone": "yellow"},
                "menuActions": [
                    {"label": "查看详情", "tone": "default"},
                    {"label": "调整额度", "tone": "default"},
                    {"label": "管理账号", "tone": "default"},
                    {"label": "删除分组", "tone": "red"},
                ],
            },
            
        ],
        "pagination": {
            "start": 1,
            "end": 7,
            "total": 7,
            "currentPage": 1,
            "totalPages": 2,
            "prevLabel": "上一页",
            "nextLabel": "下一页",
        },
        "subscriptions": {
            "title": "我的订阅",
            "subtitle": "共 6 个有效订阅，左右滑动查看更多",
            "items": [
                {
                    "id": "sub_001",
                    "name": "专业版时长卡",
                    "type": "time",
                    "typeLabel": "时长卡",
                    "tone": "cyan",
                    "statusLabel": "生效中",
                    "statusTone": "green",
                    "remainingLabel": "剩余天数",
                    "remainingValue": "45 天",
                    "metricLabel": "今日已用 / 每日限额",
                    "metricValue": "18 / 30 篇",
                    "progressPercent": 60,
                    "progressTone": "cyan",
                    "progressLeftText": "60% 已用",
                    "progressRightText": "12 篇剩余",
                    "footerHint": "下次重置: 12h 30m",
                    "footerActionLabel": "续期 →",
                    "footerActionType": "renew",
                },
                {
                    "id": "sub_002",
                    "name": "企业版时长卡",
                    "type": "time",
                    "typeLabel": "时长卡",
                    "tone": "purple",
                    "statusLabel": "生效中",
                    "statusTone": "green",
                    "remainingLabel": "剩余天数",
                    "remainingValue": "90 天",
                    "metricLabel": "今日已用 / 每日限额",
                    "metricValue": "45 / 100 篇",
                    "progressPercent": 45,
                    "progressTone": "purple",
                    "progressLeftText": "45% 已用",
                    "progressRightText": "55 篇剩余",
                    "footerHint": "下次重置: 8h 15m",
                    "footerActionLabel": "续期 →",
                    "footerActionType": "renew",
                },
                {
                    "id": "sub_003",
                    "name": "试用版时长卡",
                    "type": "time",
                    "typeLabel": "时长卡",
                    "tone": "yellow",
                    "statusLabel": "即将到期",
                    "statusTone": "yellow",
                    "remainingLabel": "剩余天数",
                    "remainingValue": "2 天",
                    "metricLabel": "今日已用 / 每日限额",
                    "metricValue": "3 / 10 篇",
                    "progressPercent": 30,
                    "progressTone": "yellow",
                    "progressLeftText": "30% 已用",
                    "progressRightText": "7 篇剩余",
                    "footerHint": "⚠️ 即将过期",
                    "footerActionLabel": "立即续期",
                    "footerActionType": "renew",
                },
                {
                    "id": "sub_004",
                    "name": "基础版余额卡",
                    "type": "balance",
                    "typeLabel": "余额卡",
                    "tone": "green",
                    "statusLabel": "预警中",
                    "statusTone": "red",
                    "remainingLabel": "剩余篇数",
                    "remainingValue": "12 篇",
                    "metricLabel": "已用 / 总额度",
                    "metricValue": "138 / 150 篇",
                    "progressPercent": 92,
                    "progressTone": "red",
                    "progressLeftText": "92% 已用",
                    "progressRightText": "低于预警阈值",
                    "footerHint": "⚠️ 余额不足",
                    "footerActionLabel": "立即充值",
                    "footerActionType": "recharge",
                },
                {
                    "id": "sub_005",
                    "name": "标准版余额卡",
                    "type": "balance",
                    "typeLabel": "余额卡",
                    "tone": "green",
                    "statusLabel": "生效中",
                    "statusTone": "green",
                    "remainingLabel": "剩余篇数",
                    "remainingValue": "856 篇",
                    "metricLabel": "已用 / 总额度",
                    "metricValue": "144 / 1000 篇",
                    "progressPercent": 14,
                    "progressTone": "green",
                    "progressLeftText": "14% 已用",
                    "progressRightText": "余额充足",
                    "footerHint": "永久有效",
                    "footerActionLabel": "充值 →",
                    "footerActionType": "recharge",
                },
                
            ],
            "purchaseCard": {
                "label": "购买新订阅",
            },
        },
        "strategyConfig": {
            "allocation": {
                "title": "智能分配策略",
                "iconTone": "purple",
                "enabled": True,
                "items": [
                    {
                        "title": "优先级自动分配",
                        "description": "根据账号优先级自动选择配额分组",
                        "enabled": True,
                        "mappings": [
                            {"label": "高优账号", "value": "专业版时长卡", "tone": "purple", "percent": 100},
                            {"label": "中优账号", "value": "标准版时长卡", "tone": "cyan", "percent": 70},
                            {"label": "低优账号", "value": "基础版余额卡", "tone": "green", "percent": 40},
                        ],
                    },
                    {
                        "title": "负载均衡",
                        "description": "平均分配同一优先级账号的配额消耗",
                        "enabled": True,
                    },
                    {
                        "title": "过期自动迁移",
                        "description": "配额到期前自动迁移到备用分组",
                        "enabled": False,
                    },
                ],
            },
            "warnings": {
                "title": "预警规则配置",
                "iconTone": "yellow",
                "resetLabel": "重置默认",
                "groups": [
                    {
                        "title": "时长卡预警",
                        "tone": "cyan",
                        "rules": [
                            {"label": "到期前提醒", "selected": "7 天", "options": ["7 天", "14 天", "30 天"]},
                            {"label": "使用率预警", "selected": "80%", "options": ["80%", "90%", "95%"]},
                        ],
                    },
                    {
                        "title": "余额卡预警",
                        "tone": "green",
                        "rules": [
                            {"label": "剩余篇数预警", "selected": "20 篇", "options": ["20 篇", "50 篇", "100 篇"]},
                            {"label": "使用率预警", "selected": "80%", "options": ["80%", "90%", "95%"]},
                        ],
                    },
                ],
                "notifyChannels": [
                    {"label": "邮件通知", "icon": "mail", "enabled": True},
                    {"label": "站内通知", "icon": "bell", "enabled": True},
                ],
                "saveLabel": "保存策略配置",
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
            "accountSearchPlaceholder": "搜索本地账号...",
            "selectedAccountsLabel": "已选择",
            "selectedAccountsEmptyText": "暂无关联账号，请搜索添加",
            "quotaLimitLabel": "额度限制（客户端二重限制）",
            "quotaLimitEnabledLabel": "启用限制",
            "quotaLimitHint": "设置 0 表示不限制，客户端将在达到任一限制时阻止发布",
            "validityLabel": "分组有效期",
            "expiryNoticeTitle": "过期提醒：",
            "expiryNoticeBody": "分组过期后，使用该配额分组的账户都将无法发布资源。建议提前续期或迁移账号。",
            "cancelLabel": "取消",
            "submitLabel": "创建分组",
            "subscriptionOptions": [
                {
                    "id": "sub_001",
                    "type": "time",
                    "typeLabel": "时长卡",
                    "name": "专业版时长卡",
                    "description": "剩余 45 天 · 每日 30 篇",
                    "tone": "cyan",
                },
                {
                    "id": "sub_004",
                    "type": "balance",
                    "typeLabel": "余额卡",
                    "name": "基础版余额卡",
                    "description": "剩余 12 篇 · 永久有效",
                    "tone": "green",
                },
                {
                    "id": "sub_002",
                    "type": "time",
                    "typeLabel": "时长卡",
                    "name": "企业版时长卡",
                    "description": "剩余 90 天 · 每日 100 篇",
                    "tone": "purple",
                },
            ],
            "accountOptions": [
                {"id": "acc_001", "name": "技术博客主号", "platform": "微信公众号", "avatar": "技", "tone": "purple"},
                {"id": "acc_002", "name": "程序猿日记", "platform": "知乎", "avatar": "程", "tone": "cyan"},
                {"id": "acc_003", "name": "运维小助手", "platform": "掘金", "avatar": "运", "tone": "green"},
                {"id": "acc_004", "name": "代码如诗", "platform": "CSDN", "avatar": "代", "tone": "orange"},
                {"id": "acc_005", "name": "极客时间", "platform": "微信公众号", "avatar": "极", "tone": "purple"},
                {"id": "acc_006", "name": "前端开发笔记", "platform": "知乎", "avatar": "前", "tone": "cyan"},
            ],
            "defaultQuotaLimit": {
                "enabled": True,
                "daily": 0,
                "weekly": 0,
                "monthly": 0,
            },
            "validityOptions": [
                {"value": 7, "label": "7 天", "description": "短期试用"},
                {"value": 30, "label": "30 天", "description": "月度方案"},
                {"value": 90, "label": "90 天", "description": "季度方案"},
                {"value": "custom", "label": "自定义", "description": "指定日期"},
            ],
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
    }


QUOTA_MANAGEMENT_PAGE_DATA = _build_quota_management_page_data()


def register_quota_management_mock_backend(app) -> None:
    """注册配额管理页专用的伪后端接口。"""

    @app.get("/api/mock/quotas/page-data")
    def quota_management_page_data():
        return jsonify(deepcopy(QUOTA_MANAGEMENT_PAGE_DATA))

    @app.post("/api/mock/quotas/groups")
    def quota_management_create_group():
        payload = request.get_json(silent=True) or {}
        page_data = deepcopy(QUOTA_MANAGEMENT_PAGE_DATA)
        subscription_map = {
            item["id"]: item for item in page_data["createModal"]["subscriptionOptions"]
        }
        account_map = {
            item["id"]: item for item in page_data["createModal"]["accountOptions"]
        }

        subscription = subscription_map.get(
            payload.get("subscriptionId"),
            page_data["createModal"]["subscriptionOptions"][0],
        )
        selected_account_ids = payload.get("selectedAccountIds") or []
        selected_accounts = [
            account_map[account_id]
            for account_id in selected_account_ids
            if account_id in account_map
        ]

        linked_accounts = [
            {
                "id": account["id"],
                "avatar": account["avatar"],
                "tone": account["tone"],
            }
            for account in selected_accounts[:3]
        ]

        now = datetime.now().strftime("%Y%m%d%H%M%S")
        validity = payload.get("validity", 7)
        if subscription["type"] == "time":
            remaining_value = f"{validity if isinstance(validity, int) else 30} 天"
            remaining_hint = "新建分组，额度尚未消耗"
            progress_percent = 0
            progress_text = "已用 0%"
            progress_tone = "cyan"
            quick_action = {"type": "renew", "label": "续期", "tone": "cyan"}
        else:
            remaining_value = "150 篇"
            remaining_hint = "新建分组，额度充足"
            progress_percent = 0
            progress_text = "已用 0%"
            progress_tone = "green"
            quick_action = {"type": "recharge", "label": "充值", "tone": "green"}

        created_group = {
            "id": f"quota_mock_{now}",
            "name": payload.get("groupName") or "未命名配额组",
            "description": payload.get("groupDesc") or "通过伪后端创建的测试分组",
            "quotaType": subscription["type"],
            "quotaTypeLabel": subscription["typeLabel"],
            "icon": "clock" if subscription["type"] == "time" else "document",
            "tone": subscription["tone"],
            "remainingValue": remaining_value,
            "remainingHint": remaining_hint,
            "progressPercent": progress_percent,
            "progressText": progress_text,
            "progressTone": progress_tone,
            "accounts": linked_accounts,
            "extraAccountCount": max(len(selected_accounts) - 3, 0),
            "status": "active",
            "statusLabel": "生效中",
            "statusTone": "green",
            "quickAction": quick_action,
            "menuActions": [
                {"label": "查看详情", "tone": "default"},
                {"label": "调整额度", "tone": "default"},
                {"label": "管理账号", "tone": "default"},
                {"label": "删除分组", "tone": "red"},
            ],
        }

        return jsonify(
            {
                "message": f'伪后端已创建配额分组“{created_group["name"]}”',
                "group": created_group,
            }
        )

    @app.post("/api/mock/quotas/renew")
    def quota_management_renew():
        payload = request.get_json(silent=True) or {}
        renew_type = payload.get("renewType", "time")
        option_id = payload.get("optionId", "")
        target_id = payload.get("targetId", "")

        return jsonify(
            {
                "message": "伪后端已接收续期/充值请求，可用于测试前端提交流程",
                "renewType": renew_type,
                "optionId": option_id,
                "targetId": target_id,
            }
        )
