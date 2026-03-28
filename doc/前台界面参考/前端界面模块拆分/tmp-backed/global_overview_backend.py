from __future__ import annotations

from copy import deepcopy
from datetime import datetime

from flask import jsonify


def _build_global_overview_page_data() -> dict:
    """全局概览页的整页 mock 数据。

    注意：
    1. 实际接口返回的是纯 JSON，不能直接携带注释。
    2. 如果你想查看带中文注释的结构说明，请查看同目录下的
       `global_overview_page_data.jsonc`。
    """

    return {
        "comments": {
            "meta": "页面元信息，包含生成时间和建议刷新间隔。",
            "page": "页面头部区域的数据。",
            "sidebar": "侧边栏消息角标数据。",
            "metrics": "顶部四张指标卡的数据列表。",
            "platformSection": "左侧平台连接状态区域的数据。",
            "activitySection": "右侧最近动态和系统运行时长的数据。",
        },
        "meta": {
            "_comment": "页面元信息",
            "generatedAt": "",
            "refreshIntervalMs": 60000,
        },
        "page": {
            "_comment": "页面头部区域",
            "title": "全局概览",
            "description": "实时监控跨平台内容发布状态",
            "systemStatus": {
                "_comment": "右上角系统状态卡片",
                "label": "系统运行正常",
                "version": "v0.1.0",
                "tone": "success",
            },
        },
        "sidebar": {
            "_comment": "侧边栏消息中心角标",
            "unreadMessageCount": 3,
        },
        "metrics": [
            {
                "id": "published",
                "label": "已发布资源",
                "value": 1284,
                "suffix": "", # 单位
                "tag": "本月",
                "accent": "purple",
                "icon": "document",
                "trend": {
                    "type": "up",
                    "label": "+12.5% 较上周",
                },
            },
            {
                "id": "platforms",
                "label": "已连接平台",
                "value": 8,
                "suffix": "",
                "tag": "活跃",
                "accent": "cyan",
                "icon": "share",
                "trend": {
                    "type": "online",
                    "label": "6 个平台在线，2 个需关注",
                },
            },
            {
                "id": "tasks",
                "label": "待处理任务",
                "value": 23,
                "suffix": "",
                "tag": "队列中",
                "accent": "orange",
                "icon": "clock",
                "trend": {
                    "type": "queue",
                    "label": "预计 45 分钟后完成",
                },
            },
            {
                "id": "successRate",
                "label": "发布成功率",
                "value": 98.2,
                "suffix": "%",
                "tag": "成功率",
                "accent": "green",
                "icon": "success",
                "trend": {
                    "type": "success",
                    "label": "仍有 3 次失败任务待重试",
                },
            },
        ],
        "platformSection": {
            "_comment": "平台连接状态区域",
            "title": "平台连接状态",
            "actionText": "管理账号 ->",
            "items": [
                {
                    "id": "wechat",
                    "name": "微信公众号",
                    "accountSummary": "2 个账号已配置",
                    "statusTone": "success",
                    "statusLabel": "全部在线",
                    "onlineAccounts": 2,
                    "totalAccounts": 2,
                    "progress": 100,
                    "accent": "green",
                    "icon": "wechat",
                    "hoverText": "",
                },
                {
                    "id": "zhihu",
                    "name": "知乎",
                    "accountSummary": "1 个账号已配置",
                    "statusTone": "success",
                    "statusLabel": "全部在线",
                    "onlineAccounts": 1,
                    "totalAccounts": 1,
                    "progress": 100,
                    "accent": "blue",
                    "icon": "zhihu",
                    "hoverText": "",
                },
                {
                    "id": "csdn",
                    "name": "CSDN",
                    "accountSummary": "3 个账号已配置",
                    "statusTone": "warning",
                    "statusLabel": "部分在线",
                    "onlineAccounts": 2,
                    "totalAccounts": 3,
                    "progress": 66.6,
                    "accent": "red",
                    "icon": "csdn",
                    "hoverText": "",
                },
                {
                    "id": "juejin",
                    "name": "掘金",
                    "accountSummary": "未配置账号",
                    "statusTone": "muted",
                    "statusLabel": "待添加账号",
                    "onlineAccounts": 0,
                    "totalAccounts": 0,
                    "progress": 0,
                    "accent": "gray",
                    "icon": "juejin",
                    "hoverText": "点击添加账号 ->",
                },
                {
                    "id": "jianshu",
                    "name": "简书",
                    "accountSummary": "2 个账号已配置",
                    "statusTone": "danger",
                    "statusLabel": "平台异常",
                    "onlineAccounts": 0,
                    "totalAccounts": 2,
                    "progress": 0,
                    "accent": "red-dark",
                    "icon": "jianshu",
                    "hoverText": "插件需要更新，点击查看详情 ->",
                },
                {
                    "id": "segmentfault",
                    "name": "思否",
                    "accountSummary": "1 个账号已配置",
                    "statusTone": "success",
                    "statusLabel": "全部在线",
                    "onlineAccounts": 1,
                    "totalAccounts": 1,
                    "progress": 100,
                    "accent": "emerald",
                    "icon": "segmentfault",
                    "hoverText": "",
                },
                {
                    "id": "xiaohongshu",
                    "name": "小红书",
                    "accountSummary": "1 个账号已配置",
                    "statusTone": "success",
                    "statusLabel": "全部在线",
                    "onlineAccounts": 1,
                    "totalAccounts": 1,
                    "progress": 100,
                    "accent": "rose",
                    "icon": "xiaohongshu",
                    "hoverText": "",
                },
                {
                    "id": "weibo",
                    "name": "微博",
                    "accountSummary": "2 个账号已配置",
                    "statusTone": "warning",
                    "statusLabel": "部分在线",
                    "onlineAccounts": 1,
                    "totalAccounts": 2,
                    "progress": 50,
                    "accent": "amber",
                    "icon": "weibo",
                    "hoverText": "",
                },
            ],
        },
        "activitySection": {
            "_comment": "最近动态区域",
            "title": "最近动态",
            "actionText": "查看全部",
            "items": [
                {
                    "id": "activity-001",
                    "messageId": "msg_20240115_007",
                    "type": "success",
                    "message": "成功发布《Selenium 自动化实战》至微信公众号",
                    "timeAgo": "2 分钟前",
                },
                {
                    "id": "activity-002",
                    "messageId": "msg_20240115_008",
                    "type": "info",
                    "message": "知乎专栏同步完成 3 篇文章",
                    "timeAgo": "15 分钟前",
                },
                {
                    "id": "activity-003",
                    "messageId": "msg_20240115_009",
                    "type": "warning",
                    "message": "CSDN 发布队列开始处理",
                    "timeAgo": "32 分钟前",
                },
                {
                    "id": "activity-004",
                    "messageId": "msg_20240115_010",
                    "type": "primary",
                    "message": "检测到 Obsidian 仓库更新",
                    "timeAgo": "1 小时前",
                },
                {
                    "id": "activity-005",
                    "messageId": "msg_20240115_011",
                    "type": "danger",
                    "message": "掘金发布失败，已进入自动重试",
                    "timeAgo": "2 小时前",
                },
            ],
            "systemUptime": {
                "label": "系统运行时间",
                "value": "14d 6h 23m",
            },
        },
    }


GLOBAL_OVERVIEW_PAGE_DATA = _build_global_overview_page_data()


def register_global_overview_mock_backend(app) -> None:
    """注册全局概览页专用的伪后端接口。"""

    @app.get("/api/mock/overview/page-data")
    def global_overview_page_data():
        page_data = deepcopy(GLOBAL_OVERVIEW_PAGE_DATA)
        page_data["meta"]["generatedAt"] = datetime.now().astimezone().isoformat(timespec="seconds")
        return jsonify(page_data)
