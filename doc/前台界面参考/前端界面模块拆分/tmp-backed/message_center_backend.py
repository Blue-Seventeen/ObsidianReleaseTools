from __future__ import annotations

from copy import deepcopy
from datetime import datetime

from flask import jsonify


def _build_message_center_page_data() -> dict:
    """消息中心页的整页 mock 数据。

    说明：
    1. 实际接口返回的是标准 JSON，不能直接写 `//` 注释。
    2. 为了方便你查看字段含义，这里额外保留了 `_comment` 字段。
    3. 如果你想看更直观的中文注释版结构说明，可以查看同目录下的
       `message_center_page_data.jsonc`。
    """

    return {
        "_comment": "消息中心整页数据，前端通过 fetch 获取后动态渲染",
        "page": {
            "_comment": "页面头部和列表基础文案",
            "title": "消息中心",
            "subtitle": "查看系统通知、任务状态及异常告警",
            "unreadCount": 3,
            "unreadSuffix": "条未读",
            "markAllReadLabel": "全部已读",
            "clearAllLabel": "清空消息",
            "listTitle": "消息列表",
            "autoRefreshLabel": "自动刷新",
            "emptyText": "暂无消息",
            "loadErrorText": "消息加载失败，请稍后重试。",
        },
        "overviewCards": [
            {
                "_comment": "顶部统计卡片，点击后会切换筛选条件",
                "id": "all",
                "filterValue": "all",
                "icon": "list",
                "tone": "purple",
                "value": "24",
                "label": "全部消息",
            },
            {
                "id": "success",
                "filterValue": "success",
                "icon": "success",
                "tone": "green",
                "value": "8",
                "label": "发布成功",
            },
            {
                "id": "error",
                "filterValue": "error",
                "icon": "error",
                "tone": "red",
                "value": "3",
                "label": "发布失败",
            },
            {
                "id": "warning",
                "filterValue": "system",
                "icon": "warning",
                "tone": "yellow",
                "value": "5",
                "label": "异常告警",
            },
            {
                "id": "quota",
                "filterValue": "quota",
                "icon": "quota",
                "tone": "orange",
                "value": "2",
                "label": "配额不足",
            },
        ],
        "filters": {
            "_comment": "顶部筛选按钮配置",
            "defaultValue": "all",
            "items": [
                {"value": "all", "label": "全部消息"},
                {"value": "unread", "label": "未读消息"},
                {"value": "success", "label": "发布成功"},
                {"value": "error", "label": "发布失败"},
                {"value": "auth", "label": "需要扫码"},
                {"value": "system", "label": "系统通知"},
            ],
        },
        "messages": [
            {
                "_comment": "单条消息列表项及详情抽屉数据",
                "id": "msg_20240115_001",
                "filters": ["all", "unread", "auth"],
                "unread": True,
                "icon": "qr",
                "tone": "cyan",
                "title": "需要扫码确认",
                "summary": "发布文章《Selenium 自动化测试实战指南》到微信公众号需要管理员扫码确认，请使用微信扫描下方二维码完成验证。",
                "statusBadge": {"label": "待处理", "tone": "cyan"},
                "platformTags": [
                    {"label": "微信公众号", "tone": "green", "style": "dot"},
                ],
                "timeText": "2分钟前",
                "highlightText": "点击查看二维码",
                "highlightTone": "cyan",
                "detail": {
                    "_comment": "抽屉详情数据",
                    "statusBadge": {"label": "待处理", "tone": "cyan"},
                    "headerIcon": "qr",
                    "headerTone": "cyan",
                    "title": "需要扫码确认",
                    "platform": {"label": "微信公众号", "tone": "green"},
                    "occurredAt": "2024-01-15 14:32:18",
                    "messageCode": "MSG_20240115_001",
                    "qrSection": {
                        "title": "微信扫码验证",
                        "instruction": "请使用微信扫描上方二维码",
                        "expireText": "二维码将在 4:59 后过期",
                        "refreshLabel": "刷新二维码",
                        "provider": "wechat",
                    },
                    "flowTitle": "发布流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "任务创建",
                            "description": "文章已加入发布队列",
                            "timeText": "14:32:18",
                        },
                        {
                            "state": "completed",
                            "title": "Markdown 渲染",
                            "description": "格式转换完成，图片预处理成功",
                            "timeText": "14:32:25",
                        },
                        {
                            "state": "completed",
                            "title": "平台登录",
                            "description": "检测到已有有效凭证",
                            "timeText": "14:32:30",
                        },
                        {
                            "state": "active",
                            "title": "安全验证",
                            "description": "等待管理员扫码确认发布操作",
                            "timeText": "14:33:05 - 进行中",
                            "hintText": "由于该账号开启了安全验证，发布文章需要管理员扫码确认",
                            "hintTone": "yellow",
                            "badgeLabel": "当前",
                        },
                        {
                            "state": "waiting",
                            "title": "正式发布",
                            "description": "等待验证通过后执行",
                            "timeText": "",
                        },
                    ],
                    "errorSection": None,
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "继续任务",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_002",
                "filters": ["all", "success"],
                "unread": False,
                "icon": "success",
                "tone": "green",
                "title": "文章发布成功",
                "summary": "文章《Obsidian 插件开发入门教程》已成功发布至知乎、CSDN、掘金三个平台，所有链接均已验证可访问。",
                "statusBadge": {"label": "成功", "tone": "green"},
                "platformTags": [
                    {"label": "知乎", "tone": "blue", "style": "dot"},
                    {"label": "CSDN", "tone": "red", "style": "dot"},
                    {"label": "掘金", "tone": "blueLight", "style": "dot"},
                ],
                "timeText": "15分钟前",
                "highlightText": "全部链接可访问",
                "highlightTone": "green",
                "detail": {
                    "statusBadge": {"label": "成功", "tone": "green"},
                    "headerIcon": "success",
                    "headerTone": "green",
                    "title": "文章发布成功",
                    "platform": {"label": "知乎 / CSDN / 掘金", "tone": "green"},
                    "occurredAt": "2024-01-15 14:19:10",
                    "messageCode": "MSG_20240115_002",
                    "qrSection": None,
                    "flowTitle": "任务流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "任务创建",
                            "description": "文章已加入发布队列",
                            "timeText": "14:10:05",
                        },
                        {
                            "state": "completed",
                            "title": "素材处理",
                            "description": "图片、标签与摘要已整理完成",
                            "timeText": "14:11:18",
                        },
                        {
                            "state": "completed",
                            "title": "多平台发布",
                            "description": "知乎、CSDN、掘金三端已全部发布成功",
                            "timeText": "14:18:42",
                        },
                        {
                            "state": "completed",
                            "title": "链接验证",
                            "description": "所有文章链接均可正常访问",
                            "timeText": "14:19:10",
                        },
                    ],
                    "errorSection": None,
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_003",
                "filters": ["all", "unread", "error", "auth"],
                "unread": True,
                "icon": "error",
                "tone": "red",
                "title": "账号凭证过期",
                "summary": "发布到微信公众号时检测到登录凭证已过期，需要重新扫码登录。任务已暂停，请重新授权后继续。",
                "statusBadge": {"label": "失败", "tone": "red"},
                "platformTags": [
                    {"label": "微信公众号", "tone": "green", "style": "dot"},
                ],
                "timeText": "30分钟前",
                "highlightText": "需要重新授权",
                "highlightTone": "red",
                "detail": {
                    "statusBadge": {"label": "失败", "tone": "red"},
                    "headerIcon": "error",
                    "headerTone": "red",
                    "title": "账号凭证过期",
                    "platform": {"label": "微信公众号", "tone": "green"},
                    "occurredAt": "2024-01-15 14:03:05",
                    "messageCode": "MSG_20240115_003",
                    "qrSection": {
                        "title": "重新扫码授权",
                        "instruction": "请重新扫描二维码完成登录授权",
                        "expireText": "二维码将在 5:00 后过期",
                        "refreshLabel": "刷新二维码",
                        "provider": "wechat",
                    },
                    "flowTitle": "发布流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "任务创建",
                            "description": "任务已加入发布队列",
                            "timeText": "14:00:15",
                        },
                        {
                            "state": "completed",
                            "title": "内容准备",
                            "description": "正文、封面与摘要已处理完成",
                            "timeText": "14:01:02",
                        },
                        {
                            "state": "failed",
                            "title": "平台鉴权失败",
                            "description": "检测到账号 AccessToken 已失效",
                            "timeText": "14:03:05",
                        },
                        {
                            "state": "waiting",
                            "title": "等待重新授权",
                            "description": "完成扫码后可重新继续发布",
                            "timeText": "",
                        },
                    ],
                    "errorSection": {
                        "title": "认证失败",
                        "subtitle": "调用微信 API 时返回 401 错误",
                        "lines": [
                            "Error: AccessToken expired",
                            "Code: 40001",
                            "Time: 2024-01-15T14:33:05+08:00",
                        ],
                    },
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_004",
                "filters": ["all", "unread", "quota"],
                "unread": True,
                "icon": "quota",
                "tone": "orange",
                "title": "发布配额不足",
                "summary": "账号「技术博客主号」的今日发布配额已用完（5/5），剩余文章将自动推迟至明日发布。如需立即发布，请升级配额或切换账号。",
                "statusBadge": {"label": "配额", "tone": "orange"},
                "platformTags": [
                    {"label": "微信公众号", "tone": "green", "style": "dot"},
                ],
                "timeText": "1小时前",
                "highlightText": "配额已耗尽",
                "highlightTone": "orange",
                "detail": {
                    "statusBadge": {"label": "配额", "tone": "orange"},
                    "headerIcon": "quota",
                    "headerTone": "orange",
                    "title": "发布配额不足",
                    "platform": {"label": "微信公众号", "tone": "green"},
                    "occurredAt": "2024-01-15 13:31:27",
                    "messageCode": "MSG_20240115_004",
                    "qrSection": None,
                    "flowTitle": "发布流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "任务创建",
                            "description": "文章已进入今日发布计划",
                            "timeText": "13:25:41",
                        },
                        {
                            "state": "completed",
                            "title": "配额检查",
                            "description": "检测到当前账号仅剩 0 次发布额度",
                            "timeText": "13:31:27",
                        },
                        {
                            "state": "waiting",
                            "title": "等待额度恢复",
                            "description": "系统将在次日重试，或等待管理员切换账号",
                            "timeText": "",
                        },
                    ],
                    "errorSection": {
                        "title": "配额告警",
                        "subtitle": "当前账号已触发今日发布上限",
                        "lines": [
                            "Account: 技术博客主号",
                            "Used Today: 5 / 5",
                            "Next Reset: 2024-01-16 00:00:00+08:00",
                        ],
                    },
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_005",
                "filters": ["all", "system"],
                "unread": False,
                "icon": "plugin",
                "tone": "yellow",
                "title": "插件连接异常",
                "summary": "Obsidian 插件与平台侧失去连接，无法接收文件变更通知。请检查插件是否正常运行，或尝试重启 Obsidian。",
                "statusBadge": {"label": "异常", "tone": "yellow"},
                "platformTags": [
                    {"label": "Obsidian Plugin", "tone": "yellow", "style": "icon"},
                ],
                "timeText": "2小时前",
                "highlightText": "等待插件恢复",
                "highlightTone": "yellow",
                "detail": {
                    "statusBadge": {"label": "异常", "tone": "yellow"},
                    "headerIcon": "plugin",
                    "headerTone": "yellow",
                    "title": "插件连接异常",
                    "platform": {"label": "Obsidian Plugin", "tone": "yellow"},
                    "occurredAt": "2024-01-15 12:11:53",
                    "messageCode": "MSG_20240115_005",
                    "qrSection": None,
                    "flowTitle": "异常追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "插件初始化",
                            "description": "桌面端插件已完成启动",
                            "timeText": "11:58:12",
                        },
                        {
                            "state": "failed",
                            "title": "连接中断",
                            "description": "心跳检测超过 3 次未响应",
                            "timeText": "12:11:53",
                        },
                        {
                            "state": "waiting",
                            "title": "等待人工恢复",
                            "description": "请检查插件是否正常运行，或尝试重启 Obsidian",
                            "timeText": "",
                        },
                    ],
                    "errorSection": {
                        "title": "插件异常详情",
                        "subtitle": "平台端无法再接收本地文件变更事件",
                        "lines": [
                            "Plugin: Obsidian Publisher",
                            "Error: heartbeat timeout",
                            "Reconnect Attempts: 3",
                        ],
                    },
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_006",
                "filters": ["all", "system"],
                "unread": False,
                "icon": "conflict",
                "tone": "pink",
                "title": "内容同步冲突",
                "summary": "检测到本地文件《Docker 容器化部署实践》与平台端内容存在冲突，平台版本更新于 2024-01-15 14:30，本地版本更新于 2024-01-15 15:20。请选择保留版本。",
                "statusBadge": {"label": "冲突", "tone": "pink"},
                "platformTags": [
                    {"label": "知乎", "tone": "blue", "style": "dot"},
                ],
                "timeText": "3小时前",
                "highlightText": "需要手动解决",
                "highlightTone": "pink",
                "detail": {
                    "statusBadge": {"label": "冲突", "tone": "pink"},
                    "headerIcon": "conflict",
                    "headerTone": "pink",
                    "title": "内容同步冲突",
                    "platform": {"label": "知乎", "tone": "blue"},
                    "occurredAt": "2024-01-15 11:05:44",
                    "messageCode": "MSG_20240115_006",
                    "qrSection": None,
                    "flowTitle": "同步流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "本地文件检测",
                            "description": "发现文章《Docker 容器化部署实践》发生修改",
                            "timeText": "10:58:01",
                        },
                        {
                            "state": "completed",
                            "title": "平台内容拉取",
                            "description": "同步获取远端最新版本用于比对",
                            "timeText": "11:02:19",
                        },
                        {
                            "state": "failed",
                            "title": "内容冲突判定",
                            "description": "本地与远端均存在未合并变更，自动同步已终止",
                            "timeText": "11:05:44",
                        },
                    ],
                    "errorSection": {
                        "title": "冲突详情",
                        "subtitle": "需要人工选择保留版本后再继续同步",
                        "lines": [
                            "Remote Updated: 2024-01-15 14:30",
                            "Local Updated: 2024-01-15 15:20",
                            "Strategy: manual merge required",
                        ],
                    },
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_007",
                "filters": ["all", "success"],
                "unread": False,
                "icon": "success",
                "tone": "green",
                "title": "成功发布《Selenium 自动化实战》至微信公众号",
                "summary": "文章已成功发布到微信公众号，封面、摘要与正文样式均已校验通过，公众号侧访问正常。",
                "statusBadge": {"label": "成功", "tone": "green"},
                "platformTags": [
                    {"label": "微信公众号", "tone": "green", "style": "dot"},
                ],
                "timeText": "2分钟前",
                "highlightText": "发布链路完成",
                "highlightTone": "green",
                "detail": {
                    "statusBadge": {"label": "成功", "tone": "green"},
                    "headerIcon": "success",
                    "headerTone": "green",
                    "title": "成功发布《Selenium 自动化实战》至微信公众号",
                    "platform": {"label": "微信公众号", "tone": "green"},
                    "occurredAt": "2024-01-15 14:58:21",
                    "messageCode": "MSG_20240115_007",
                    "qrSection": None,
                    "flowTitle": "发布流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "任务创建",
                            "description": "文章已加入微信公众号发布队列",
                            "timeText": "14:54:08",
                        },
                        {
                            "state": "completed",
                            "title": "内容渲染",
                            "description": "代码块、图片与引用样式已完成转换",
                            "timeText": "14:55:10",
                        },
                        {
                            "state": "completed",
                            "title": "平台发布",
                            "description": "微信公众号草稿创建成功并已正式提交",
                            "timeText": "14:57:42",
                        },
                        {
                            "state": "completed",
                            "title": "结果回写",
                            "description": "发布结果已同步回本地工作台",
                            "timeText": "14:58:21",
                        },
                    ],
                    "errorSection": None,
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_008",
                "filters": ["all", "success"],
                "unread": False,
                "icon": "success",
                "tone": "blue",
                "title": "知乎专栏同步完成 3 篇文章",
                "summary": "最新的 3 篇文章已同步到知乎专栏，封面图与标签已自动复用上一版配置。",
                "statusBadge": {"label": "成功", "tone": "green"},
                "platformTags": [
                    {"label": "知乎", "tone": "blue", "style": "dot"},
                ],
                "timeText": "15分钟前",
                "highlightText": "3 篇已同步",
                "highlightTone": "green",
                "detail": {
                    "statusBadge": {"label": "成功", "tone": "green"},
                    "headerIcon": "success",
                    "headerTone": "green",
                    "title": "知乎专栏同步完成 3 篇文章",
                    "platform": {"label": "知乎", "tone": "blue"},
                    "occurredAt": "2024-01-15 14:45:02",
                    "messageCode": "MSG_20240115_008",
                    "qrSection": None,
                    "flowTitle": "同步流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "文章比对",
                            "description": "检测到知乎专栏有 3 篇文章需要更新",
                            "timeText": "14:39:14",
                        },
                        {
                            "state": "completed",
                            "title": "内容同步",
                            "description": "标题、摘要与正文内容已批量写入",
                            "timeText": "14:42:50",
                        },
                        {
                            "state": "completed",
                            "title": "结果校验",
                            "description": "3 篇文章全部返回成功状态",
                            "timeText": "14:45:02",
                        },
                    ],
                    "errorSection": None,
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_009",
                "filters": ["all", "unread", "system"],
                "unread": True,
                "icon": "list",
                "tone": "yellow",
                "title": "CSDN 发布队列开始处理",
                "summary": "CSDN 平台当前检测到 6 篇待发布文章，系统已开始逐条处理并分配账号配额。",
                "statusBadge": {"label": "处理中", "tone": "cyan"},
                "platformTags": [
                    {"label": "CSDN", "tone": "red", "style": "dot"},
                ],
                "timeText": "32分钟前",
                "highlightText": "队列处理中",
                "highlightTone": "cyan",
                "detail": {
                    "statusBadge": {"label": "处理中", "tone": "cyan"},
                    "headerIcon": "list",
                    "headerTone": "yellow",
                    "title": "CSDN 发布队列开始处理",
                    "platform": {"label": "CSDN", "tone": "red"},
                    "occurredAt": "2024-01-15 14:28:11",
                    "messageCode": "MSG_20240115_009",
                    "qrSection": None,
                    "flowTitle": "队列流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "队列扫描",
                            "description": "已扫描到 6 篇待发布文章",
                            "timeText": "14:27:40",
                        },
                        {
                            "state": "active",
                            "title": "任务派发",
                            "description": "正在按优先级向 CSDN 账号分配发布任务",
                            "timeText": "14:28:11 - 进行中",
                            "badgeLabel": "当前",
                        },
                        {
                            "state": "waiting",
                            "title": "结果回收",
                            "description": "等待全部任务执行完成后统一回写状态",
                            "timeText": "",
                        },
                    ],
                    "errorSection": None,
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_010",
                "filters": ["all", "system"],
                "unread": False,
                "icon": "plugin",
                "tone": "purple",
                "title": "检测到 Obsidian 仓库更新",
                "summary": "本地 Obsidian 仓库有新的文章与资源文件变更，系统已触发增量索引并准备进入下一轮同步。",
                "statusBadge": {"label": "系统", "tone": "purple"},
                "platformTags": [
                    {"label": "Obsidian", "tone": "purple", "style": "dot"},
                ],
                "timeText": "1小时前",
                "highlightText": "增量索引已触发",
                "highlightTone": "purple",
                "detail": {
                    "statusBadge": {"label": "系统", "tone": "purple"},
                    "headerIcon": "plugin",
                    "headerTone": "purple",
                    "title": "检测到 Obsidian 仓库更新",
                    "platform": {"label": "Obsidian", "tone": "purple"},
                    "occurredAt": "2024-01-15 13:52:36",
                    "messageCode": "MSG_20240115_010",
                    "qrSection": None,
                    "flowTitle": "检测流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "文件监听",
                            "description": "监控到仓库中新增 2 篇文章，修改 4 个资源文件",
                            "timeText": "13:51:58",
                        },
                        {
                            "state": "completed",
                            "title": "索引构建",
                            "description": "增量索引已重建完成，等待后续同步调度",
                            "timeText": "13:52:36",
                        },
                    ],
                    "errorSection": None,
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
            {
                "id": "msg_20240115_011",
                "filters": ["all", "unread", "error"],
                "unread": True,
                "icon": "error",
                "tone": "red",
                "title": "掘金发布失败，已进入自动重试",
                "summary": "掘金平台返回发布接口异常，系统已自动转入重试队列，并将在下一轮窗口再次提交。",
                "statusBadge": {"label": "失败", "tone": "red"},
                "platformTags": [
                    {"label": "掘金", "tone": "blueLight", "style": "dot"},
                ],
                "timeText": "2小时前",
                "highlightText": "自动重试中",
                "highlightTone": "red",
                "detail": {
                    "statusBadge": {"label": "失败", "tone": "red"},
                    "headerIcon": "error",
                    "headerTone": "red",
                    "title": "掘金发布失败，已进入自动重试",
                    "platform": {"label": "掘金", "tone": "blueLight"},
                    "occurredAt": "2024-01-15 12:48:07",
                    "messageCode": "MSG_20240115_011",
                    "qrSection": None,
                    "flowTitle": "重试流程追踪",
                    "flowSteps": [
                        {
                            "state": "completed",
                            "title": "任务创建",
                            "description": "文章已进入掘金发布队列",
                            "timeText": "12:43:22",
                        },
                        {
                            "state": "failed",
                            "title": "接口调用失败",
                            "description": "掘金接口返回 5xx 错误，正式发布未完成",
                            "timeText": "12:48:07",
                        },
                        {
                            "state": "active",
                            "title": "自动重试排队",
                            "description": "系统将在下一个时间窗口自动再次提交",
                            "timeText": "12:48:09 - 进行中",
                            "badgeLabel": "当前",
                        },
                    ],
                    "errorSection": {
                        "title": "平台接口异常",
                        "subtitle": "掘金发布接口返回临时错误，系统已安排自动重试",
                        "lines": [
                            "Platform: juejin",
                            "HTTP Status: 502",
                            "Retry Attempt: 1/3",
                        ],
                    },
                    "actions": {
                        "primaryLabel": "重试任务",
                        "secondaryLabel": "查看原文",
                        "tertiaryLabel": "忽略",
                    },
                },
            },
        ],
        "interactionText": {
            "_comment": "前端交互提示文案",
            "deleteConfirm": "确定要删除这条消息吗？",
            "clearConfirm": "确定要清空所有消息吗？此操作不可恢复。",
            "markAllReadSuccess": "伪后端已接收“全部已读”请求",
            "clearAllSuccess": "伪后端已接收“清空消息”请求",
            "dismissSuccess": "伪后端已接收“忽略消息”请求",
            "viewOriginalHint": "伪后端仅用于测试前端渲染，这里没有真实原文地址。",
            "loadingText": "消息数据加载中...",
        },
    }


MESSAGE_CENTER_PAGE_DATA = _build_message_center_page_data()


def register_message_center_mock_backend(app) -> None:
    """注册消息中心页专用的伪后端接口。"""

    @app.get("/api/mock/messages/page-data")
    def message_center_page_data():
        return jsonify(deepcopy(MESSAGE_CENTER_PAGE_DATA))

    @app.post("/api/mock/messages/mark-all-read")
    def message_center_mark_all_read():
        return jsonify(
            {
                "_comment": "全部已读操作结果",
                "message": "伪后端已接收“全部已读”请求，可用于测试前端状态更新。",
            }
        )

    @app.post("/api/mock/messages/clear")
    def message_center_clear():
        return jsonify(
            {
                "_comment": "清空消息操作结果",
                "message": "伪后端已接收“清空消息”请求，可用于测试前端空态渲染。",
            }
        )

    @app.post("/api/mock/messages/<message_id>/retry")
    def message_center_retry(message_id: str):
        return jsonify(
            {
                "_comment": "重试任务操作结果",
                "message": f"伪后端已接收消息 {message_id} 的重试请求。",
                "statusBadge": {"label": "处理中", "tone": "cyan"},
                "highlightText": "已重新加入队列",
                "highlightTone": "cyan",
                "timeText": "刚刚",
            }
        )

    @app.post("/api/mock/messages/<message_id>/refresh-qr")
    def message_center_refresh_qr(message_id: str):
        refreshed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return jsonify(
            {
                "_comment": "刷新二维码操作结果",
                "message": f"伪后端已为消息 {message_id} 生成新的二维码有效期。",
                "expireText": "二维码将在 5:00 后过期",
                "refreshedAt": refreshed_at,
            }
        )

    @app.post("/api/mock/messages/<message_id>/dismiss")
    def message_center_dismiss(message_id: str):
        return jsonify(
            {
                "_comment": "忽略消息操作结果",
                "message": f"伪后端已接收消息 {message_id} 的忽略请求。",
            }
        )


if __name__ == "__main__":
    from flask import Flask

    standalone_app = Flask(__name__)
    register_message_center_mock_backend(standalone_app)
    standalone_app.run(host="127.0.0.1", port=5011, debug=True)
