from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime

from flask import Response, request


def _json_response(payload: dict, status: int = 200) -> Response:
    return Response(
        json.dumps(payload, ensure_ascii=False, indent=2),
        status=status,
        mimetype="application/json",
    )


PLATFORMS = [
    {"id": "wechat", "name": "微信公众号", "shortName": "微信", "aliases": ["wx", "wechat", "gzh", "公众号", "公号"], "symbol": "微", "tone": "green", "avatarClass": "bg-accent-green/20 text-accent-green", "dotClass": "bg-accent-green"},
    {"id": "zhihu", "name": "知乎", "shortName": "知乎", "aliases": ["zh", "zhihu"], "symbol": "知", "tone": "blue", "avatarClass": "bg-blue-500/20 text-blue-400", "dotClass": "bg-blue-500"},
    {"id": "csdn", "name": "CSDN", "shortName": "CSDN", "aliases": ["csdn", "博客"], "symbol": "C", "tone": "red", "avatarClass": "bg-red-500/20 text-red-400", "dotClass": "bg-red-500"},
    {"id": "juejin", "name": "掘金", "shortName": "掘金", "aliases": ["jj", "juejin"], "symbol": "掘", "tone": "cyan", "avatarClass": "bg-cyan-500/20 text-cyan-400", "dotClass": "bg-cyan-500"},
    {"id": "jianshu", "name": "简书", "shortName": "简书", "aliases": ["js", "jianshu"], "symbol": "简", "tone": "orange", "avatarClass": "bg-orange-500/20 text-orange-400", "dotClass": "bg-orange-500"},
    {"id": "bilibili", "name": "哔哩哔哩", "shortName": "B站", "aliases": ["b", "b站", "bilibili", "bl"], "symbol": "B", "tone": "pink", "avatarClass": "bg-pink-500/20 text-pink-400", "dotClass": "bg-pink-500"},
]


def _tag(label: str, class_name: str) -> dict:
    return {"label": label, "className": class_name}


def _account(
    account_id: str,
    name: str,
    handle: str,
    avatar_text: str,
    avatar_class: str,
    platform_id: str,
    status_code: str,
    status_label: str,
    status_tone: str,
    status_pulse: bool,
    priority_code: str,
    priority_label: str,
    priority_class: str,
    tags: list[dict],
    monthly_text: str,
    monthly_percent: int,
    monthly_bar_class: str,
    quota_type_label: str,
    quota_type_tone: str,
    quota_value_text: str,
    quota_percent: int,
    quota_bar_class: str,
    last_sync_text: str,
    last_sync_class: str,
    secondary_action: dict,
    drawer_status_text: str,
    drawer_status_tone: str,
    drawer_stats: list[dict],
) -> dict:
    return {
        "_comment": "账号行数据。表格、下拉菜单、右侧详情抽屉都从这里取值。",
        "id": account_id,
        "name": name,
        "handle": handle,
        "avatarText": avatar_text,
        "avatarClass": avatar_class,
        "platformId": platform_id,
        "statusCode": status_code,
        "statusLabel": status_label,
        "statusTone": status_tone,
        "statusPulse": status_pulse,
        "priorityCode": priority_code,
        "priorityLabel": priority_label,
        "priorityClass": priority_class,
        "tags": tags,
        "monthlyPublished": {"text": monthly_text, "percent": monthly_percent, "barClass": monthly_bar_class},
        "quota": {"typeLabel": quota_type_label, "typeTone": quota_type_tone, "valueText": quota_value_text, "percent": quota_percent, "barClass": quota_bar_class},
        "lastSyncText": last_sync_text,
        "lastSyncClass": last_sync_class,
        "secondaryAction": secondary_action,
        "menuActions": [
            {"type": "detail", "label": "查看详情", "tone": "default"},
            {"type": "test", "label": "测试连接", "tone": "default"},
            {"type": "copy", "label": "复制配置", "tone": "default"},
            {"type": "delete", "label": "删除账号", "tone": "danger"},
        ],
        "drawer": {"statusText": drawer_status_text, "statusTone": drawer_status_tone, "stats": drawer_stats},
    }


ACCOUNTS = [
    _account("acc_001", "技术笔记", "gh_3a2b4c", "技", "bg-gradient-to-br from-accent-purple to-accent-cyan", "wechat", "online", "在线", "green", True, "high", "高优", "bg-accent-purple/20 text-accent-purple border border-accent-purple/30", [_tag("技术", "bg-blue-500/20 text-blue-400 border border-blue-500/30"), _tag("后端", "bg-green-500/20 text-green-400 border border-green-500/30"), _tag("Go", "bg-cyan-500/20 text-cyan-400 border border-cyan-500/30")], "28 / ∞", 28, "bg-accent-green", "时长卡", "cyan", "45 天", 75, "bg-gradient-to-r from-accent-cyan to-accent-purple", "2 分钟前", "text-gray-400", {"type": "sync", "label": "同步", "icon": "sync", "toneClass": "hover:text-accent-cyan"}, "运行正常", "green", [{"label": "本月发布统计", "value": "28 篇", "hint": "较上月 +12%"}, {"label": "总阅读量", "value": "45.2K", "hint": "平均 1.6K / 篇"}, {"label": "最后同步时间", "value": "2026-03-28 14:32:18", "hint": "最近一次同步成功"}]),
    _account("acc_002", "程序员小记", "prog_wang", "程", "bg-gradient-to-br from-blue-400 to-blue-600", "zhihu", "online", "在线", "green", False, "medium", "中优", "bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/30", [_tag("职场", "bg-purple-500/20 text-purple-400 border border-purple-500/30"), _tag("经验", "bg-indigo-500/20 text-indigo-400 border border-indigo-500/30")], "38 / ∞", 60, "bg-blue-500", "API 配额", "gray", "无限制", 100, "bg-blue-500", "5 分钟前", "text-gray-400", {"type": "sync", "label": "同步", "icon": "sync", "toneClass": "hover:text-accent-cyan"}, "运行正常", "green", [{"label": "本月发布统计", "value": "38 篇", "hint": "较上周 +5 篇"}, {"label": "总浏览量", "value": "12.4K", "hint": "收藏率 7.8%"}, {"label": "最后同步时间", "value": "2026-03-28 14:29:11", "hint": "账号凭证状态稳定"}]),
    _account("acc_003", "代码人生", "csdn_code_life", "码", "bg-gradient-to-br from-red-500 to-orange-500", "csdn", "error", "异常", "red", True, "low", "低优", "bg-gray-500/20 text-gray-400 border border-gray-500/30", [_tag("存量号", "bg-red-500/20 text-red-400 border border-red-500/30"), _tag("待修复", "bg-yellow-500/20 text-yellow-400 border border-yellow-500/30")], "4 / 50", 8, "bg-accent-red", "余额卡", "green", "3 篇", 12, "bg-gradient-to-r from-accent-green to-emerald-400", "登录失败", "text-accent-red", {"type": "reauth", "label": "重新授权", "icon": "warning", "toneClass": "hover:text-accent-red"}, "登录凭证已过期", "red", [{"label": "本月发布统计", "value": "4 篇", "hint": "最近 3 天无新增"}, {"label": "异常次数", "value": "6 次", "hint": "近 24 小时连续失败"}, {"label": "最后同步时间", "value": "2026-03-28 08:15:04", "hint": "建议立即重新扫码授权"}]),
    _account("acc_004", "前端成长日志", "juejin_frontend_lab", "前", "bg-gradient-to-br from-cyan-400 to-blue-500", "juejin", "online", "在线", "green", False, "medium", "中优", "bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/30", [_tag("前端", "bg-yellow-500/20 text-yellow-400 border border-yellow-500/30"), _tag("Vue", "bg-pink-500/20 text-pink-400 border border-pink-500/30"), _tag("面试", "bg-rose-500/20 text-rose-400 border border-rose-500/30")], "28 / 50", 56, "bg-cyan-500", "余额卡", "green", "22 篇", 44, "bg-gradient-to-r from-blue-400 to-blue-500", "10 分钟前", "text-gray-400", {"type": "sync", "label": "同步", "icon": "sync", "toneClass": "hover:text-accent-cyan"}, "发布状态稳定", "green", [{"label": "本月发布统计", "value": "28 篇", "hint": "转化率 12.6%"}, {"label": "互动量", "value": "3.4K", "hint": "点赞 / 收藏 / 评论总和"}, {"label": "最后同步时间", "value": "2026-03-28 14:21:05", "hint": "同步耗时 1.8 秒"}]),
    _account("acc_005", "运维日记", "gh_9f8e1d", "维", "bg-gradient-to-br from-accent-purple to-pink-500", "wechat", "syncing", "同步中", "yellow", True, "high", "高优", "bg-accent-purple/20 text-accent-purple border border-accent-purple/30", [_tag("运维", "bg-cyan-500/20 text-cyan-400 border border-cyan-500/30"), _tag("Docker", "bg-green-500/20 text-green-400 border border-green-500/30")], "17 / 100", 17, "bg-accent-yellow", "时长卡", "cyan", "60 天", 80, "bg-gradient-to-r from-accent-cyan to-accent-purple", "同步进行中...", "text-accent-yellow", {"type": "cancel-sync", "label": "取消同步", "icon": "close", "toneClass": "hover:text-accent-red"}, "后台正在同步最新文章", "yellow", [{"label": "本月发布统计", "value": "17 篇", "hint": "同步队列剩余 3 篇"}, {"label": "排队时长", "value": "01:24", "hint": "最近任务仍在执行"}, {"label": "最后同步时间", "value": "2026-03-28 14:34:12", "hint": "进度 67%"}]),
    _account("acc_006", "闲置账号", "csdn_inactive", "闲", "bg-gradient-to-br from-red-500 to-red-700", "csdn", "offline", "离线", "gray", False, "low", "低优", "bg-gray-500/20 text-gray-400 border border-gray-500/30", [_tag("闲置", "bg-red-500/20 text-red-400 border border-red-500/30")], "0 / 50", 0, "bg-accent-red", "已禁用", "red", "--", 0, "bg-accent-red", "7 天前", "text-gray-400", {"type": "enable", "label": "启用账号", "icon": "check", "toneClass": "hover:text-accent-green"}, "账号已停用", "gray", [{"label": "本月发布统计", "value": "0 篇", "hint": "最近 30 天未投放"}, {"label": "停用时长", "value": "7 天", "hint": "可手动重新启用"}, {"label": "最后同步时间", "value": "2026-03-21 09:12:30", "hint": "停用前状态正常"}]),
]


def _build_page_data() -> dict:
    return {
        "_comment": "账号管理页面整页 mock 数据。所有可视内容都由前端从这里拉取。",
        "page": {
            "_comment": "页面标题、按钮、搜索文案。",
            "title": "账号管理",
            "subtitle": "集中管理多平台发布账号，监控状态、凭证与配额。",
            "primaryActionLabel": "添加账号",
            "searchPlaceholder": "搜索账号...",
            "selectAllLabel": "全选",
            "batchDeleteLabel": "批量删除",
            "batchEnableLabel": "批量启用",
            "emptyText": "没有符合当前筛选条件的账号。",
            "loadingText": "正在从伪后端加载账号管理数据...",
            "retryLabel": "重新加载",
        },
        "headerSummary": {"_comment": "头部统计条配置。statusKey 会被前端映射为统计数量。", "items": [{"statusKey": "online", "tone": "green", "pulse": True, "suffix": "个账号在线"}, {"statusKey": "syncing", "tone": "yellow", "pulse": True, "suffix": "个同步中"}, {"statusKey": "attention", "tone": "red", "pulse": True, "suffix": "个需要处理"}]},
        "platformCatalog": {"_comment": "平台定义。平台卡片、下拉筛选、弹窗搜索平台共用。", "items": deepcopy(PLATFORMS)},
        "filters": {"_comment": "列表筛选器文案和选项。", "platformAllLabel": "全部平台", "statusAllLabel": "全部状态", "statusOptions": [{"value": "online", "label": "在线"}, {"value": "syncing", "label": "同步中"}, {"value": "error", "label": "异常"}, {"value": "offline", "label": "离线"}]},
        "table": {"_comment": "账号表格列定义与账号列表。", "columns": [{"key": "selection", "label": ""}, {"key": "account", "label": "账号信息"}, {"key": "platform", "label": "平台"}, {"key": "status", "label": "状态"}, {"key": "priority", "label": "优先级"}, {"key": "tags", "label": "标签"}, {"key": "published", "label": "本月发布"}, {"key": "quota", "label": "配额状态"}, {"key": "lastSync", "label": "最后同步"}, {"key": "actions", "label": "操作"}], "accounts": deepcopy(ACCOUNTS)},
        "pagination": {"_comment": "分页栏文案。前端固定每页 5 条。", "prevLabel": "上一页", "nextLabel": "下一页"},
        "securityNotice": {"_comment": "页面底部的安全提醒。", "title": "账号安全建议", "items": ["建议每 30 天更新一次 Cookie 或 Token，避免因平台安全策略导致发布中断。", "重要账号建议开启双因素认证，并在系统中配置备用凭证。", "当前检测到 1 个账号存在登录风险（CSDN - 代码人生），建议立即重新授权。"], "actionLabel": "安全检测"},
        "addModal": {
            "_comment": "添加账号弹窗的结构化数据。",
            "title": "添加新账号",
            "subtitle": "配置多平台发布账号及发文策略",
            "platformSearchPlaceholder": "搜索平台...",
            "accountNameLabel": "账号名称",
            "accountNamePlaceholder": "输入账号显示名称",
            "accountHandleLabel": "账号标识",
            "accountHandlePlaceholder": "输入平台账号 / User ID / Open ID",
            "authorNameLabel": "作者名称",
            "authorNamePlaceholder": "输入作者昵称或团队名称",
            "tagsLabel": "账号标签",
            "tagInputPlaceholder": "输入标签后按回车添加",
            "tagsHelperText": "用于内容分组和筛选，可添加多个。",
            "defaultTags": ["技术", "主账号"],
            "tabs": [{"id": "quota", "label": "配额配置"}, {"id": "login", "label": "登录方式"}, {"id": "advanced", "label": "高级配置"}],
            "quotaTab": {"groupLabel": "配额分组", "groupOptions": [{"value": "time-pro", "label": "专业版时长卡", "noticeTone": "cyan", "noticeText": "时长卡：按有效期计费"}, {"value": "balance-basic", "label": "基础版余额卡", "noticeTone": "green", "noticeText": "余额卡：按篇数计费"}, {"value": "trial", "label": "试用版 7 天卡", "noticeTone": "yellow", "noticeText": "试用卡：适合测试接入流程"}], "limitLabel": "发文频率限制", "limitHelperText": "0 表示不限制，使用配额分组默认值。", "limitFields": [{"id": "daily", "label": "每日上限", "defaultValue": 0}, {"id": "weekly", "label": "每周上限", "defaultValue": 0}, {"id": "monthly", "label": "每月上限", "defaultValue": 0}], "priorityLabel": "账号优先级", "priorityOptions": [{"value": "high", "label": "高优"}, {"value": "medium", "label": "中优"}, {"value": "low", "label": "低优"}], "expiryToggleLabel": "账号有效期", "expiryOptions": [{"value": 7, "label": "7 天"}, {"value": 30, "label": "30 天"}, {"value": 90, "label": "90 天"}, {"value": "custom", "label": "自定义"}], "expiryHelperText": "到期后凭证自动标记过期，账号需重新授权。", "templateLabel": "发文模板", "templateOptions": [{"value": "default", "label": "默认模板（保留原始格式）"}, {"value": "tech", "label": "技术文章模板（代码高亮优化）"}, {"value": "minimal", "label": "极简风格模板（纯文本 + 图片）"}, {"value": "rich", "label": "富媒体模板（卡片式布局）"}], "templatePreviewLabel": "预览模板"},
            "loginTab": {"description": "根据平台特性选择至少一种登录方式。", "methods": [{"id": "credential", "label": "凭据登录（扫码 / 自动注入）", "description": "启动后打开浏览器进行扫码登录，自动保存凭据用于下次自动注入。", "badgeLabel": "推荐", "enabledByDefault": True, "buttonLabel": "启动扫码登录", "fields": []}, {"id": "password", "label": "账号密码登录", "description": "适用于允许账号密码登录的平台。", "enabledByDefault": False, "fields": [{"id": "passwordAccount", "label": "账号 / 邮箱 / 手机号", "type": "text", "placeholder": "输入登录账号"}, {"id": "passwordSecret", "label": "密码", "type": "password", "placeholder": "输入登录密码"}]}, {"id": "api", "label": "API 接口调用", "description": "适用于提供开放平台密钥的平台。", "enabledByDefault": False, "fields": [{"id": "apiKey", "label": "AppID / Access Key", "type": "text", "placeholder": "输入 AppID 或 Access Key"}, {"id": "apiSecret", "label": "SecretKey / Access Secret", "type": "password", "placeholder": "输入 SecretKey 或 Access Secret"}]}], "testButtonLabel": "测试连接"},
            "advancedTab": {"jsonLabel": "高级配置（JSON）", "jsonDescription": "覆盖插件默认发文配置，如评论设置、排版规则等。", "jsonPlaceholder": '{\n  "comment": {\n    "enabled": true,\n    "autoReply": false\n  },\n  "format": {\n    "codeHighlight": "monokai",\n    "imageCompress": true\n  }\n}', "helperLinks": ["加载默认配置", "验证 JSON 格式"]},
            "footer": {"enableAfterCreateLabel": "添加后立即启用", "cancelLabel": "取消", "submitLabel": "确认添加"},
        },
        "reauthModal": {"_comment": "重新授权弹窗文案。", "title": "需要重新授权", "description": 'CSDN 账号 "代码人生" 的登录凭证已过期，请重新扫码或登录以恢复同步能力。', "cancelLabel": "稍后处理", "confirmLabel": "立即授权"},
    }


ACCOUNT_MANAGEMENT_PAGE_DATA = _build_page_data()


def _build_created_account(payload: dict) -> dict:
    platform = next((item for item in PLATFORMS if item["id"] == payload.get("platformId")), PLATFORMS[0])
    quota_groups = {item["value"]: item for item in ACCOUNT_MANAGEMENT_PAGE_DATA["addModal"]["quotaTab"]["groupOptions"]}
    templates = {item["value"]: item for item in ACCOUNT_MANAGEMENT_PAGE_DATA["addModal"]["quotaTab"]["templateOptions"]}
    quota_group = quota_groups.get(payload.get("quotaGroup"), ACCOUNT_MANAGEMENT_PAGE_DATA["addModal"]["quotaTab"]["groupOptions"][0])
    template = templates.get(payload.get("templateId"), ACCOUNT_MANAGEMENT_PAGE_DATA["addModal"]["quotaTab"]["templateOptions"][0])
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    enabled = bool(payload.get("enableAfterCreate", True))
    priority = payload.get("priority", "medium")
    priority_map = {
        "high": ("高优", "bg-accent-purple/20 text-accent-purple border border-accent-purple/30"),
        "medium": ("中优", "bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/30"),
        "low": ("低优", "bg-gray-500/20 text-gray-400 border border-gray-500/30"),
    }
    priority_label, priority_class = priority_map[priority]
    tags = payload.get("tags") or ["新接入"]
    tag_classes = [
        "bg-blue-500/20 text-blue-400 border border-blue-500/30",
        "bg-green-500/20 text-green-400 border border-green-500/30",
        "bg-cyan-500/20 text-cyan-400 border border-cyan-500/30",
        "bg-purple-500/20 text-purple-400 border border-purple-500/30",
    ]
    return {
        "_comment": "创建账号接口返回的新账号对象。前端可直接插入表格重新渲染。",
        "id": f"acc_mock_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "name": payload.get("accountName") or "未命名账号",
        "handle": payload.get("accountHandle") or "new_account",
        "avatarText": (payload.get("accountName") or "新")[:1],
        "avatarClass": "bg-gradient-to-br from-accent-purple to-accent-cyan",
        "platformId": platform["id"],
        "statusCode": "online" if enabled else "offline",
        "statusLabel": "在线" if enabled else "离线",
        "statusTone": "green" if enabled else "gray",
        "statusPulse": enabled,
        "priorityCode": priority,
        "priorityLabel": priority_label,
        "priorityClass": priority_class,
        "tags": [{"label": tag, "className": tag_classes[index % len(tag_classes)]} for index, tag in enumerate(tags)],
        "monthlyPublished": {"text": "0 / 50", "percent": 0, "barClass": "bg-accent-purple"},
        "quota": {"typeLabel": quota_group["label"], "typeTone": quota_group["noticeTone"], "valueText": "待初始化", "percent": 0, "barClass": "bg-gradient-to-r from-accent-purple to-accent-cyan"},
        "lastSyncText": "刚刚创建",
        "lastSyncClass": "text-accent-cyan",
        "secondaryAction": {"type": "test", "label": "测试连接", "icon": "sync", "toneClass": "hover:text-accent-cyan"},
        "menuActions": [{"type": "detail", "label": "查看详情", "tone": "default"}, {"type": "test", "label": "测试连接", "tone": "default"}, {"type": "copy", "label": "复制配置", "tone": "default"}, {"type": "delete", "label": "删除账号", "tone": "danger"}],
        "drawer": {"statusText": "新账号已创建，等待首次同步", "statusTone": "green" if enabled else "gray", "stats": [{"label": "账号作者", "value": payload.get("authorName") or "未填写", "hint": f"模板：{template['label']}"}, {"label": "配额分组", "value": quota_group["label"], "hint": quota_group["noticeText"]}, {"label": "创建时间", "value": now, "hint": "来自账号管理伪后端"}]},
    }


def register_account_management_mock_backend(app) -> None:
    @app.get("/api/mock/accounts/page-data")
    def account_management_page_data():
        return _json_response(deepcopy(ACCOUNT_MANAGEMENT_PAGE_DATA))

    @app.post("/api/mock/accounts/create")
    def account_management_create():
        payload = request.get_json(silent=True) or {}
        account = _build_created_account(payload)
        return _json_response({"_comment": "创建账号接口的 mock 响应。message 用于提示，account 用于前端插入表格。", "message": f'伪后端已接收新账号 "{account["name"]}"，可用于测试创建后的重渲染。', "account": account})

    @app.post("/api/mock/accounts/test-connection")
    def account_management_test_connection():
        payload = request.get_json(silent=True) or {}
        return _json_response({"_comment": "测试连接接口的 mock 响应。前端可读取 message 和 detail。", "ok": True, "message": f'伪后端已完成 "{payload.get("accountName") or "未命名账号"}" 的连接测试。', "detail": {"_comment": "连接测试结果详情。", "platformId": payload.get("platformId") or "unknown", "usedLoginMethods": payload.get("loginMethods") or [], "checkedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "statusLabel": "连接成功"}})
