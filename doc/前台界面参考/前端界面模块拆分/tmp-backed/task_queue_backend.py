from __future__ import annotations

from copy import deepcopy

from flask import jsonify


TASK_QUEUE_PAGE_DATA = {
    "_comment": "任务队列页面的整页 mock 数据，前端通过 fetch 获取后动态渲染。",
    "page": {
        "_comment": "页面顶部文案、文档标题、默认筛选值和抽屉默认任务。",
        "title": "任务队列",
        "subtitle": "实时监控内容发布与同步任务，动态观察队列负载与执行细节",
        "documentTitle": "Obsidian Publisher - 任务队列",
        "drawerDefaultTaskId": "task_20260328_001",
        "filters": {
            "_comment": "顶部筛选器选项。",
            "defaultValue": "all",
            "items": [
                {"value": "all", "label": "全部任务"},
                {"value": "publish", "label": "仅看发布"},
                {"value": "sync", "label": "仅看同步"},
            ],
        },
    },
    "queueOverview": {
        "_comment": "队列状态和顶部四张统计卡片。",
        "status": {
            "text": "队列运行中",
            "accent": "cyan",
            "parallelLabel": "并发",
            "activeWorkers": 3,
            "maxWorkers": 5,
            "isPaused": False,
        },
        "summaryCards": [
            {
                "id": "running",
                "icon": "clock",
                "accent": "purple",
                "badge": "进行中",
                "pulse": True,
                "value": 3,
                "label": "正在执行",
                "helperBadges": [
                    {"label": "微", "accent": "green"},
                    {"label": "知", "accent": "blue"},
                    {"label": "C", "accent": "red"},
                ],
            },
            {
                "id": "waiting",
                "icon": "queue",
                "accent": "yellow",
                "badge": "等待中",
                "value": 12,
                "label": "队列等待",
                "helperText": "预计 18 分钟完成",
            },
            {
                "id": "completed",
                "icon": "success",
                "accent": "green",
                "badge": "今日",
                "value": 47,
                "label": "已完成",
                "helperText": "成功率 98.2%",
                "helperAccent": "green",
            },
            {
                "id": "retry",
                "icon": "retry",
                "accent": "red",
                "badge": "告警",
                "value": 2,
                "label": "失败重试",
                "helperText": "最大重试 3/3",
            },
        ],
    },
    "tasks": {
        "_comment": "任务列表数据，running 是执行中，pending 是排队中。",
        "running": [
            {
                "id": "task_20260328_001",
                "title": "Selenium 自动化测试实战指南",
                "statusText": "执行中",
                "statusAccent": "cyan",
                "priority": "high",
                "priorityLabel": "高优",
                "platform": {"name": "微信公众号", "accent": "green"},
                "taskType": {"value": "publish", "label": "发布文章"},
                "elapsed": "00:45",
                "progress": 65,
                "currentStep": "正在上传图片 3/5...",
                "detail": {
                    "icon": "document",
                    "accent": "purple",
                    "logs": [
                        {"time": "14:32:18", "message": "任务创建并加入队列"},
                        {"time": "14:32:20", "message": "开始执行，已分配到微信公众号账号"},
                        {"time": "14:32:25", "message": "Markdown 渲染完成"},
                        {"time": "14:33:05", "message": "正在上传图片 3/5...", "highlight": True},
                    ],
                    "dispatches": [
                        {"platform": "微信公众号", "accent": "green", "statusText": "发布成功"},
                        {"platform": "知乎", "accent": "cyan", "statusText": "同步中...", "pulse": True},
                        {"platform": "CSDN", "accent": "gray", "statusText": "等待中", "dimmed": True},
                    ],
                    "actions": [
                        {"key": "terminate", "label": "终止任务", "variant": "danger"},
                        {"key": "view-source", "label": "查看原文", "variant": "default"},
                    ],
                },
            },
            {
                "id": "task_20260328_002",
                "title": "Obsidian 插件开发入门教程",
                "statusText": "执行中",
                "statusAccent": "cyan",
                "priority": "normal",
                "priorityLabel": "中优",
                "platform": {"name": "知乎", "accent": "blue"},
                "taskType": {"value": "publish", "label": "发布文章"},
                "elapsed": "01:12",
                "progress": 32,
                "currentStep": "正在转换 Markdown 格式...",
                "detail": {
                    "icon": "document",
                    "accent": "cyan",
                    "logs": [
                        {"time": "14:31:02", "message": "任务创建并分配至知乎通道"},
                        {"time": "14:31:14", "message": "解析 frontmatter 完成"},
                        {"time": "14:31:28", "message": "正在转换 Markdown 格式...", "highlight": True},
                    ],
                    "dispatches": [
                        {"platform": "知乎", "accent": "cyan", "statusText": "处理中", "pulse": True},
                        {"platform": "掘金", "accent": "gray", "statusText": "等待分发", "dimmed": True},
                    ],
                    "actions": [
                        {"key": "terminate", "label": "终止任务", "variant": "danger"},
                        {"key": "inspect-log", "label": "查看日志", "variant": "default"},
                    ],
                },
            },
            {
                "id": "task_20260328_003",
                "title": "Python 爬虫反爬策略总结",
                "statusText": "执行中",
                "statusAccent": "cyan",
                "priority": "low",
                "priorityLabel": "低优",
                "platform": {"name": "CSDN", "accent": "red"},
                "taskType": {"value": "sync", "label": "同步更新"},
                "elapsed": "02:30",
                "progress": 15,
                "currentStep": "等待平台回执...",
                "detail": {
                    "icon": "sync",
                    "accent": "red",
                    "logs": [
                        {"time": "14:28:09", "message": "任务已进入同步队列"},
                        {"time": "14:28:16", "message": "远端草稿比对完成"},
                        {"time": "14:28:31", "message": "等待平台回执...", "highlight": True},
                    ],
                    "dispatches": [
                        {"platform": "CSDN", "accent": "red", "statusText": "等待接口响应", "pulse": True},
                    ],
                    "actions": [
                        {"key": "terminate", "label": "终止任务", "variant": "danger"},
                        {"key": "inspect-log", "label": "查看日志", "variant": "default"},
                    ],
                },
            },
        ],
        "pending": [
            {
                "id": "task_20260328_004",
                "title": "Markdown 高级语法技巧 20 条",
                "statusText": "等待中",
                "statusAccent": "yellow",
                "priority": "high",
                "priorityLabel": "高优",
                "queuePosition": 1,
                "platform": {"name": "微信公众号", "accent": "green"},
                "taskType": {"value": "publish", "label": "发布文章"},
                "detail": {
                    "icon": "queue",
                    "accent": "yellow",
                    "logs": [
                        {"time": "14:35:02", "message": "任务已创建，等待空闲通道"},
                        {"time": "14:35:08", "message": "当前队列位置 #1", "highlight": True},
                    ],
                    "dispatches": [{"platform": "微信公众号", "accent": "yellow", "statusText": "等待中"}],
                    "actions": [{"key": "view-source", "label": "查看原文", "variant": "default"}],
                },
            },
            {
                "id": "task_20260328_005",
                "title": "2026 前端工程化趋势预测",
                "statusText": "等待中",
                "statusAccent": "yellow",
                "priority": "normal",
                "priorityLabel": "中优",
                "queuePosition": 2,
                "platform": {"name": "掘金", "accent": "blue"},
                "taskType": {"value": "publish", "label": "发布文章"},
                "detail": {
                    "icon": "queue",
                    "accent": "blue",
                    "logs": [{"time": "14:36:10", "message": "任务已入队，等待发布通道空闲"}],
                    "dispatches": [{"platform": "掘金", "accent": "blue", "statusText": "排队中"}],
                    "actions": [{"key": "view-source", "label": "查看原文", "variant": "default"}],
                },
            },
            {
                "id": "task_20260328_006",
                "title": "Docker 容器化部署实录",
                "statusText": "等待中",
                "statusAccent": "yellow",
                "priority": "low",
                "priorityLabel": "低优",
                "queuePosition": 3,
                "platform": {"name": "知乎", "accent": "blue"},
                "taskType": {"value": "sync", "label": "同步更新"},
                "detail": {
                    "icon": "queue",
                    "accent": "green",
                    "logs": [{"time": "14:38:40", "message": "等待同步窗口"}],
                    "dispatches": [{"platform": "知乎", "accent": "blue", "statusText": "队列位置 #3"}],
                    "actions": [{"key": "view-source", "label": "查看原文", "variant": "default"}],
                },
            },
        ],
    },
    "platformLoads": [
        {"name": "微信公众号", "accent": "green", "statusText": "2/3 任务", "usagePercent": 66},
        {"name": "知乎", "accent": "blue", "statusText": "1/3 任务", "usagePercent": 33},
        {"name": "CSDN", "accent": "red", "statusText": "1/3 任务", "usagePercent": 33},
        {"name": "掘金", "accent": "gray", "statusText": "0/3 空闲", "usagePercent": 0},
    ],
    "recentCompleted": [
        {
            "id": "task_20260328_101",
            "title": "Git 工作流最佳实践",
            "result": "success",
            "resultText": "发布成功",
            "relativeTime": "2 分钟前",
            "statusText": "已完成",
            "statusAccent": "green",
            "platform": {"name": "微信公众号", "accent": "green"},
            "detail": {
                "icon": "success",
                "accent": "green",
                "logs": [
                    {"time": "14:20:18", "message": "任务创建完成"},
                    {"time": "14:21:10", "message": "图文上传完成"},
                    {"time": "14:21:23", "message": "发布成功"},
                ],
                "dispatches": [{"platform": "微信公众号", "accent": "green", "statusText": "发布成功"}],
                "actions": [{"key": "view-source", "label": "查看原文", "variant": "default"}],
            },
        },
        {
            "id": "task_20260328_102",
            "title": "Linux 性能调优笔记",
            "result": "success",
            "resultText": "同步成功",
            "relativeTime": "5 分钟前",
            "statusText": "已完成",
            "statusAccent": "green",
            "platform": {"name": "知乎", "accent": "blue"},
            "detail": {
                "icon": "success",
                "accent": "green",
                "logs": [
                    {"time": "14:12:16", "message": "同步任务启动"},
                    {"time": "14:14:08", "message": "已写入远端草稿"},
                    {"time": "14:14:21", "message": "同步成功"},
                ],
                "dispatches": [{"platform": "知乎", "accent": "blue", "statusText": "同步成功"}],
                "actions": [{"key": "view-source", "label": "查看原文", "variant": "default"}],
            },
        },
        {
            "id": "task_20260328_103",
            "title": "Vue3 组合式函数设计模式",
            "result": "failed",
            "resultText": "失败",
            "relativeTime": "8 分钟前",
            "statusText": "失败",
            "statusAccent": "red",
            "platform": {"name": "CSDN", "accent": "red"},
            "detail": {
                "icon": "warning",
                "accent": "red",
                "logs": [
                    {"time": "14:08:16", "message": "任务已分配至 CSDN 通道"},
                    {"time": "14:08:32", "message": "接口返回 429，触发重试"},
                    {"time": "14:09:40", "message": "重试达到上限，任务失败", "highlight": True},
                ],
                "dispatches": [{"platform": "CSDN", "accent": "red", "statusText": "失败"}],
                "actions": [
                    {"key": "retry", "label": "重新入队", "variant": "danger"},
                    {"key": "inspect-log", "label": "查看日志", "variant": "default"},
                ],
            },
        },
    ],
}


def register_task_queue_mock_backend(app) -> None:
    @app.get("/api/mock/tasks/page-data")
    def task_queue_page_data():
        return jsonify(deepcopy(TASK_QUEUE_PAGE_DATA))
