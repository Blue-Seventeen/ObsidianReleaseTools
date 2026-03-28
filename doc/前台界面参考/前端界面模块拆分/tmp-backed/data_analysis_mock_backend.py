from __future__ import annotations

from copy import deepcopy


def _summary_card(comment: str, key: str, label: str, value: str, detail: str, direction: str, trend_value: str) -> dict:
    return {
        "_comment": comment,
        "key": key,
        "label": label,
        "value": value,
        "detail": detail,
        "trend": {
            "_comment": "趋势徽标。direction 可选 up、down、neutral。",
            "direction": direction,
            "value": trend_value,
        },
    }


def _stat(label: str, value: str, icon: str) -> dict:
    return {
        "_comment": "热门内容条目中的统计项。",
        "label": label,
        "value": value,
        "icon": icon,
    }


def _ranking_item(
    comment: str,
    title: str,
    platform: str,
    primary_label: str,
    primary_value: str,
    primary_icon: str,
    secondary_label: str,
    secondary_value: str,
    secondary_icon: str,
    progress: int,
) -> dict:
    return {
        "_comment": comment,
        "title": title,
        "platform": platform,
        "primaryStat": _stat(primary_label, primary_value, primary_icon),
        "secondaryStat": _stat(secondary_label, secondary_value, secondary_icon),
        "progress": progress,
    }


def _platform_performance_row(
    comment: str,
    platform: str,
    publish_count: str,
    read_count: str,
    engagement_rate: str,
    fan_growth: str,
    trend_direction: str,
    trend_value: str,
) -> dict:
    return {
        "_comment": comment,
        "platform": platform,
        "publishCount": publish_count,
        "readCount": read_count,
        "engagementRate": engagement_rate,
        "fanGrowth": fan_growth,
        "trend": {
            "_comment": "平台效能对比里的趋势信息。direction 可选 up、down、neutral。",
            "direction": trend_direction,
            "value": trend_value,
        },
    }


PAGE = {
    "_comment": "页面级文案。前端会把这些文字渲染到数据分析页头部。",
    "title": "数据分析",
    "subtitle": "深度洞察发布效能与平台表现",
    "updatedAt": "2026-03-28 14:30",
}


META = {
    "_comment": "渲染页面所需的元信息，包括时间维度、指标维度、排行方式和平台信息。",
    "defaultPeriod": "day",
    "defaultMetric": "read",
    "periods": {
        "_comment": "顶部时间筛选按钮文案。",
        "day": {"label": "今日"},
        "week": {"label": "本周"},
        "month": {"label": "本月"},
        "year": {"label": "全年"},
        "all": {"label": "全部"},
    },
    "metrics": {
        "_comment": "趋势图指标按钮文案。",
        "read": {"label": "阅读量"},
        "publish": {"label": "发布量"},
        "engagement": {"label": "互动数"},
        "fans": {"label": "粉丝数"},
        "revenue": {"label": "收益数"},
    },
    "rankingMetrics": {
        "_comment": "热门内容排行的排序维度。",
        "read": {"label": "按阅读量"},
        "like": {"label": "按点赞数"},
        "share": {"label": "按分享数"},
    },
    "platforms": {
        "_comment": "平台元数据。这里只保留业务含义，不放颜色等前端表现配置。",
        "wechat": {
            "name": "微信公众号",
            "badgeText": "微",
        },
        "zhihu": {
            "name": "知乎",
            "badgeText": "知",
        },
        "csdn": {
            "name": "CSDN",
            "badgeText": "C",
        },
        "juejin": {
            "name": "掘金",
            "badgeText": "掘",
        },
        "xhs": {
            "name": "小红书",
            "badgeText": "红",
        },
    },
}


PERIOD_ANALYTICS = {
    "day": {
        "_comment": "今日视角下的 KPI 卡片和趋势图数据。",
        "summaryCards": [
            _summary_card("总阅读量卡片。", "read", "总阅读量", "12.8K", "较昨日 +2,450", "up", "+23.5%"),
            _summary_card("互动转化率卡片。", "engagement", "互动转化率", "5.2%", "赞+评+藏+转+关 / 阅读", "up", "+5.2%"),
            _summary_card("新增粉丝数卡片。", "fans", "新增粉丝数", "+156", "较昨日 +23", "up", "+18.3%"),
            _summary_card("资源收益卡片。", "revenue", "资源收益", "¥286", "较昨日 +¥45", "up", "+32.1%"),
        ],
        "trend": {
            "_comment": "当前时间维度下的趋势图数据。labels 是横轴，series 按指标拆分多平台序列。",
            "subtitle": "今日多平台内容表现走势",
            "labels": ["00:00", "04:00", "08:00", "12:00", "16:00", "20:00", "23:59"],
            "series": {
                "_comment": "read、publish、engagement、fans、revenue 五类趋势序列。",
                "read": {
                    "wechat": [1200, 800, 3500, 4200, 3800, 5200, 2800],
                    "zhihu": [800, 600, 2200, 2800, 2500, 3200, 1800],
                    "csdn": [600, 400, 1200, 1600, 1400, 1800, 900],
                    "juejin": [400, 300, 800, 1000, 900, 1200, 600],
                    "xhs": [300, 200, 600, 800, 700, 900, 400],
                },
                "publish": {
                    "wechat": [0, 0, 2, 1, 0, 3, 0],
                    "zhihu": [0, 0, 1, 2, 0, 1, 0],
                    "csdn": [0, 0, 1, 0, 1, 0, 0],
                    "juejin": [0, 0, 0, 1, 0, 1, 0],
                    "xhs": [0, 0, 1, 1, 0, 2, 0],
                },
                "engagement": {
                    "wechat": [80, 45, 280, 320, 290, 420, 180],
                    "zhihu": [120, 80, 350, 420, 380, 480, 220],
                    "csdn": [30, 20, 80, 100, 90, 120, 50],
                    "juejin": [40, 25, 70, 85, 75, 100, 45],
                    "xhs": [60, 35, 110, 140, 120, 160, 80],
                },
                "fans": {
                    "wechat": [25, 12, 58, 62, 55, 78, 35],
                    "zhihu": [18, 8, 42, 48, 42, 58, 28],
                    "csdn": [8, 5, 18, 22, 18, 25, 12],
                    "juejin": [6, 3, 12, 15, 12, 18, 8],
                    "xhs": [12, 6, 28, 32, 28, 38, 18],
                },
                "revenue": {
                    "wechat": [12, 5, 45, 52, 48, 68, 32],
                    "zhihu": [8, 4, 32, 38, 35, 48, 22],
                    "csdn": [3, 2, 12, 15, 12, 18, 8],
                    "juejin": [2, 1, 8, 10, 8, 12, 5],
                    "xhs": [4, 2, 15, 18, 15, 22, 10],
                },
            },
        },
    },
    "week": {
        "_comment": "本周视角下的 KPI 卡片和趋势图数据。",
        "summaryCards": [
            _summary_card("总阅读量卡片。", "read", "总阅读量", "86.5K", "较上周 +12,450", "up", "+16.8%"),
            _summary_card("互动转化率卡片。", "engagement", "互动转化率", "6.8%", "赞+评+藏+转+关 / 阅读", "up", "+1.6%"),
            _summary_card("新增粉丝数卡片。", "fans", "新增粉丝数", "+892", "较上周 +156", "up", "+21.4%"),
            _summary_card("资源收益卡片。", "revenue", "资源收益", "¥1,856", "较上周 +¥324", "up", "+17.4%"),
        ],
        "trend": {
            "_comment": "当前时间维度下的趋势图数据。labels 是横轴，series 按指标拆分多平台序列。",
            "subtitle": "本周多平台内容表现走势",
            "labels": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
            "series": {
                "_comment": "read、publish、engagement、fans、revenue 五类趋势序列。",
                "read": {
                    "wechat": [15000, 16200, 18500, 17200, 19800, 22000, 20500],
                    "zhihu": [10000, 10800, 12200, 11500, 13200, 14500, 13800],
                    "csdn": [5500, 5800, 6500, 6200, 7200, 8000, 7500],
                    "juejin": [3500, 3800, 4200, 4000, 4800, 5200, 4900],
                    "xhs": [2500, 2800, 3200, 3000, 3600, 4000, 3800],
                },
                "publish": {
                    "wechat": [3, 4, 5, 3, 6, 8, 6],
                    "zhihu": [2, 3, 4, 3, 4, 6, 4],
                    "csdn": [2, 2, 3, 2, 3, 4, 3],
                    "juejin": [1, 2, 2, 2, 3, 3, 3],
                    "xhs": [2, 3, 3, 2, 4, 5, 4],
                },
                "engagement": {
                    "wechat": [980, 1150, 1420, 1280, 1650, 1920, 1750],
                    "zhihu": [820, 950, 1180, 1080, 1380, 1620, 1480],
                    "csdn": [280, 320, 380, 350, 450, 520, 480],
                    "juejin": [320, 380, 450, 420, 520, 620, 580],
                    "xhs": [380, 450, 550, 480, 650, 780, 720],
                },
                "fans": {
                    "wechat": [280, 320, 380, 350, 450, 520, 480],
                    "zhihu": [220, 250, 300, 280, 350, 420, 380],
                    "csdn": [95, 110, 130, 120, 150, 180, 165],
                    "juejin": [65, 75, 90, 85, 105, 125, 115],
                    "xhs": [85, 100, 120, 110, 140, 165, 150],
                },
                "revenue": {
                    "wechat": [165, 195, 245, 220, 285, 335, 305],
                    "zhihu": [105, 125, 155, 140, 180, 215, 195],
                    "csdn": [45, 52, 62, 58, 72, 85, 78],
                    "juejin": [28, 35, 42, 38, 48, 58, 52],
                    "xhs": [42, 52, 65, 58, 78, 95, 85],
                },
            },
        },
    },
    "month": {
        "_comment": "本月视角下的 KPI 卡片和趋势图数据。",
        "summaryCards": [
            _summary_card("总阅读量卡片。", "read", "总阅读量", "358.2K", "较上月 +48,250", "up", "+15.6%"),
            _summary_card("互动转化率卡片。", "engagement", "互动转化率", "7.2%", "赞+评+藏+转+关 / 阅读", "up", "+0.9%"),
            _summary_card("新增粉丝数卡片。", "fans", "新增粉丝数", "+3,456", "较上月 +892", "up", "+34.7%"),
            _summary_card("资源收益卡片。", "revenue", "资源收益", "¥8,245", "较上月 +¥1,856", "up", "+29.1%"),
        ],
        "trend": {
            "_comment": "当前时间维度下的趋势图数据。labels 是横轴，series 按指标拆分多平台序列。",
            "subtitle": "本月多平台内容表现走势",
            "labels": ["第1周", "第2周", "第3周", "第4周"],
            "series": {
                "_comment": "read、publish、engagement、fans、revenue 五类趋势序列。",
                "read": {
                    "wechat": [85000, 92000, 105000, 98000],
                    "zhihu": [58000, 62000, 72000, 68000],
                    "csdn": [32000, 35000, 38000, 36000],
                    "juejin": [22000, 24000, 28000, 26000],
                    "xhs": [15000, 18000, 22000, 20000],
                },
                "publish": {
                    "wechat": [18, 22, 25, 20],
                    "zhihu": [15, 18, 20, 16],
                    "csdn": [12, 14, 15, 13],
                    "juejin": [10, 12, 14, 11],
                    "xhs": [14, 16, 18, 15],
                },
                "engagement": {
                    "wechat": [5800, 6800, 8200, 7200],
                    "zhihu": [5200, 5800, 7200, 6500],
                    "csdn": [1800, 2100, 2400, 2200],
                    "juejin": [2200, 2600, 3100, 2800],
                    "xhs": [2800, 3400, 4200, 3800],
                },
                "fans": {
                    "wechat": [1650, 1920, 2280, 1980],
                    "zhihu": [1350, 1580, 1880, 1650],
                    "csdn": [580, 680, 780, 720],
                    "juejin": [420, 480, 580, 520],
                    "xhs": [550, 680, 850, 750],
                },
                "revenue": {
                    "wechat": [980, 1150, 1420, 1220],
                    "zhihu": [680, 780, 950, 850],
                    "csdn": [280, 320, 380, 340],
                    "juejin": [180, 220, 280, 240],
                    "xhs": [280, 350, 450, 380],
                },
            },
        },
    },
    "year": {
        "_comment": "全年视角下的 KPI 卡片和趋势图数据。",
        "summaryCards": [
            _summary_card("总阅读量卡片。", "read", "总阅读量", "2.85M", "较上年 +485K", "up", "+20.5%"),
            _summary_card("互动转化率卡片。", "engagement", "互动转化率", "6.5%", "赞+评+藏+转+关 / 阅读", "up", "+3.4%"),
            _summary_card("新增粉丝数卡片。", "fans", "新增粉丝数", "+28.5K", "较上年 +5.2K", "up", "+22.3%"),
            _summary_card("资源收益卡片。", "revenue", "资源收益", "¥68.5K", "较上年 +¥12.8K", "up", "+23.0%"),
        ],
        "trend": {
            "_comment": "当前时间维度下的趋势图数据。labels 是横轴，series 按指标拆分多平台序列。",
            "subtitle": "全年多平台内容表现走势",
            "labels": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
            "series": {
                "_comment": "read、publish、engagement、fans、revenue 五类趋势序列。",
                "read": {
                    "wechat": [45000, 52000, 48000, 61000, 58000, 72000, 68000, 85000, 92000, 88000, 95000, 128500],
                    "zhihu": [32000, 35000, 33000, 42000, 40000, 48000, 45000, 55000, 60000, 58000, 62000, 85000],
                    "csdn": [18000, 20000, 19000, 24000, 23000, 28000, 26000, 32000, 35000, 33000, 36000, 48000],
                    "juejin": [12000, 13500, 12500, 16000, 15200, 19000, 17800, 22000, 24000, 23000, 25000, 35000],
                    "xhs": [8000, 9500, 8800, 12000, 11000, 14500, 13500, 17500, 19500, 18800, 21000, 32000],
                },
                "publish": {
                    "wechat": [20, 24, 22, 28, 26, 32, 30, 38, 42, 40, 45, 58],
                    "zhihu": [18, 20, 19, 24, 22, 28, 26, 32, 36, 34, 38, 52],
                    "csdn": [15, 18, 16, 20, 19, 24, 22, 28, 30, 29, 32, 42],
                    "juejin": [12, 14, 13, 16, 15, 19, 18, 22, 24, 23, 26, 35],
                    "xhs": [14, 16, 15, 20, 18, 24, 22, 28, 32, 30, 34, 48],
                },
                "engagement": {
                    "wechat": [2800, 3500, 3200, 4200, 3900, 5200, 4800, 6500, 7200, 6800, 7500, 10800],
                    "zhihu": [3200, 3800, 3500, 4800, 4500, 5800, 5400, 7200, 8000, 7600, 8400, 12200],
                    "csdn": [900, 1100, 1000, 1350, 1250, 1680, 1550, 2100, 2350, 2200, 2450, 3600],
                    "juejin": [1100, 1350, 1250, 1650, 1550, 2050, 1920, 2550, 2850, 2700, 3000, 4450],
                    "xhs": [1400, 1750, 1600, 2200, 2050, 2750, 2580, 3400, 3850, 3650, 4100, 6250],
                },
                "fans": {
                    "wechat": [850, 1050, 950, 1250, 1150, 1520, 1420, 1880, 2120, 2000, 2250, 3350],
                    "zhihu": [720, 880, 800, 1080, 980, 1320, 1220, 1620, 1820, 1720, 1950, 2880],
                    "csdn": [320, 395, 360, 480, 440, 585, 545, 720, 815, 765, 865, 1280],
                    "juejin": [245, 305, 275, 370, 340, 455, 425, 565, 640, 600, 680, 1020],
                    "xhs": [320, 405, 365, 505, 465, 630, 590, 795, 905, 855, 975, 1500],
                },
                "revenue": {
                    "wechat": [520, 680, 620, 850, 780, 1050, 980, 1320, 1500, 1420, 1600, 2450],
                    "zhihu": [380, 480, 440, 620, 565, 780, 720, 980, 1120, 1050, 1200, 1850],
                    "csdn": [165, 210, 190, 265, 240, 330, 305, 415, 470, 440, 500, 750],
                    "juejin": [105, 138, 125, 175, 160, 225, 208, 285, 325, 305, 350, 545],
                    "xhs": [155, 205, 185, 265, 240, 340, 315, 435, 500, 470, 540, 860],
                },
            },
        },
    },
    "all": {
        "_comment": "累计视角下的 KPI 卡片和趋势图数据。",
        "summaryCards": [
            _summary_card("总阅读量卡片。", "read", "总阅读量", "8.52M", "累计总阅读量", "neutral", "累计"),
            _summary_card("互动转化率卡片。", "engagement", "互动转化率", "6.8%", "全平台平均互动转化", "neutral", "总览"),
            _summary_card("新增粉丝数卡片。", "fans", "新增粉丝数", "+125.8K", "累计新增粉丝", "neutral", "累计"),
            _summary_card("资源收益卡片。", "revenue", "资源收益", "¥185.6K", "累计总收益", "neutral", "累计"),
        ],
        "trend": {
            "_comment": "当前时间维度下的趋势图数据。labels 是横轴，series 按指标拆分多平台序列。",
            "subtitle": "累计历史多平台内容表现走势",
            "labels": ["2023年", "2024年", "2025年", "2026年"],
            "series": {
                "_comment": "read、publish、engagement、fans、revenue 五类趋势序列。",
                "read": {
                    "wechat": [1250000, 2850000, 3200000, 1220000],
                    "zhihu": [850000, 1920000, 2150000, 850000],
                    "csdn": [420000, 980000, 1150000, 450000],
                    "juejin": [280000, 650000, 780000, 320000],
                    "xhs": [180000, 450000, 620000, 280000],
                },
                "publish": {
                    "wechat": [245, 520, 580, 220],
                    "zhihu": [198, 425, 480, 195],
                    "csdn": [165, 350, 395, 165],
                    "juejin": [125, 280, 335, 145],
                    "xhs": [145, 320, 385, 175],
                },
                "engagement": {
                    "wechat": [85000, 195000, 228000, 92000],
                    "zhihu": [72000, 168000, 198000, 82000],
                    "csdn": [18000, 42000, 52000, 22500],
                    "juejin": [22000, 52000, 65000, 28500],
                    "xhs": [28000, 72000, 95000, 42000],
                },
                "fans": {
                    "wechat": [18500, 42500, 48500, 15800],
                    "zhihu": [15200, 35800, 41200, 13800],
                    "csdn": [6200, 14800, 17500, 6200],
                    "juejin": [4800, 11500, 14200, 5200],
                    "xhs": [5800, 14200, 18800, 7200],
                },
                "revenue": {
                    "wechat": [12500, 28500, 32500, 12200],
                    "zhihu": [8800, 19800, 22800, 9200],
                    "csdn": [3200, 7500, 8800, 3500],
                    "juejin": [2100, 5200, 6500, 2800],
                    "xhs": [3100, 7800, 10200, 4500],
                },
            },
        },
    },
}


TOP_CONTENT = {
    "_comment": "热门内容排行。itemsByMetric 会根据下拉框排序方式切换不同列表。",
    "defaultMetric": "read",
    "itemsByMetric": {
        "read": [
            _ranking_item(
                "按阅读量排序的第 1 条内容。",
                "Selenium 自动化测试实战：从零搭建企业级测试框架",
                "wechat",
                "阅读",
                "12.5K",
                "eye",
                "点赞",
                "892",
                "heart",
                100,
            ),
            _ranking_item(
                "按阅读量排序的第 2 条内容。",
                "Obsidian 插件开发指南：构建你的知识管理系统",
                "zhihu",
                "阅读",
                "9.8K",
                "eye",
                "点赞",
                "654",
                "heart",
                78,
            ),
            _ranking_item(
                "按阅读量排序的第 3 条内容。",
                "多平台内容分发策略：一次编写，处处发布",
                "juejin",
                "阅读",
                "8.2K",
                "eye",
                "点赞",
                "521",
                "heart",
                65,
            ),
            _ranking_item(
                "按阅读量排序的第 4 条内容。",
                "Python 爬虫进阶：反反爬策略与数据清洗实战",
                "csdn",
                "阅读",
                "6.5K",
                "eye",
                "点赞",
                "438",
                "heart",
                52,
            ),
            _ranking_item(
                "按阅读量排序的第 5 条内容。",
                "Markdown 高级语法：提升写作效率的 20 个技巧",
                "xhs",
                "阅读",
                "5.1K",
                "eye",
                "点赞",
                "389",
                "heart",
                40,
            ),
        ],
        "like": [
            _ranking_item(
                "按点赞数排序的第 1 条内容。",
                "Selenium 自动化测试实战：从零搭建企业级测试框架",
                "wechat",
                "点赞",
                "892",
                "heart",
                "阅读",
                "12.5K",
                "eye",
                100,
            ),
            _ranking_item(
                "按点赞数排序的第 2 条内容。",
                "Obsidian 插件开发指南：构建你的知识管理系统",
                "zhihu",
                "点赞",
                "654",
                "heart",
                "阅读",
                "9.8K",
                "eye",
                73,
            ),
            _ranking_item(
                "按点赞数排序的第 3 条内容。",
                "多平台内容分发策略：一次编写，处处发布",
                "juejin",
                "点赞",
                "521",
                "heart",
                "阅读",
                "8.2K",
                "eye",
                58,
            ),
            _ranking_item(
                "按点赞数排序的第 4 条内容。",
                "Python 爬虫进阶：反反爬策略与数据清洗实战",
                "csdn",
                "点赞",
                "438",
                "heart",
                "阅读",
                "6.5K",
                "eye",
                49,
            ),
            _ranking_item(
                "按点赞数排序的第 5 条内容。",
                "Markdown 高级语法：提升写作效率的 20 个技巧",
                "xhs",
                "点赞",
                "389",
                "heart",
                "阅读",
                "5.1K",
                "eye",
                44,
            ),
        ],
        "share": [
            _ranking_item(
                "按分享数排序的第 1 条内容。",
                "多平台内容分发策略：一次编写，处处发布",
                "juejin",
                "分享",
                "316",
                "share",
                "收藏",
                "228",
                "bookmark",
                100,
            ),
            _ranking_item(
                "按分享数排序的第 2 条内容。",
                "Selenium 自动化测试实战：从零搭建企业级测试框架",
                "wechat",
                "分享",
                "284",
                "share",
                "收藏",
                "192",
                "bookmark",
                90,
            ),
            _ranking_item(
                "按分享数排序的第 3 条内容。",
                "Obsidian 插件开发指南：构建你的知识管理系统",
                "zhihu",
                "分享",
                "248",
                "share",
                "收藏",
                "176",
                "bookmark",
                78,
            ),
            _ranking_item(
                "按分享数排序的第 4 条内容。",
                "Markdown 高级语法：提升写作效率的 20 个技巧",
                "xhs",
                "分享",
                "201",
                "share",
                "收藏",
                "154",
                "bookmark",
                64,
            ),
            _ranking_item(
                "按分享数排序的第 5 条内容。",
                "Python 爬虫进阶：反反爬策略与数据清洗实战",
                "csdn",
                "分享",
                "176",
                "share",
                "收藏",
                "133",
                "bookmark",
                56,
            ),
        ],
    },
}


PLATFORM_PERFORMANCE = {
    "_comment": "平台效能对比数据。按时间维度拆分，前端直接渲染表格，不再自行从趋势序列推导。",
    "day": [
        _platform_performance_row("今日平台效能第 1 行。", "wechat", "7", "12.8K", "5.2%", "+156", "up", "+12%"),
        _platform_performance_row("今日平台效能第 2 行。", "zhihu", "4", "8.1K", "7.8%", "+92", "up", "+8%"),
        _platform_performance_row("今日平台效能第 3 行。", "csdn", "2", "4.3K", "4.1%", "+38", "neutral", "0%"),
        _platform_performance_row("今日平台效能第 4 行。", "juejin", "2", "3.0K", "6.5%", "+27", "down", "-3%"),
        _platform_performance_row("今日平台效能第 5 行。", "xhs", "4", "2.9K", "9.1%", "+41", "up", "+5%"),
    ],
    "week": [
        _platform_performance_row("本周平台效能第 1 行。", "wechat", "35", "129.2K", "7.1%", "+2.8K", "up", "+15%"),
        _platform_performance_row("本周平台效能第 2 行。", "zhihu", "26", "85.0K", "8.1%", "+2.2K", "up", "+11%"),
        _platform_performance_row("本周平台效能第 3 行。", "csdn", "19", "46.7K", "6.0%", "+950", "up", "+3%"),
        _platform_performance_row("本周平台效能第 4 行。", "juejin", "16", "30.4K", "11.0%", "+660", "up", "+7%"),
        _platform_performance_row("本周平台效能第 5 行。", "xhs", "23", "22.9K", "13.2%", "+870", "up", "+9%"),
    ],
    "month": [
        _platform_performance_row("本月平台效能第 1 行。", "wechat", "45", "58.2K", "5.2%", "+1,240", "up", "+12%"),
        _platform_performance_row("本月平台效能第 2 行。", "zhihu", "38", "36.9K", "8.7%", "+892", "up", "+8%"),
        _platform_performance_row("本月平台效能第 3 行。", "csdn", "32", "19.7K", "3.1%", "+456", "neutral", "0%"),
        _platform_performance_row("本月平台效能第 4 行。", "juejin", "28", "13.9K", "6.4%", "+328", "down", "-3%"),
        _platform_performance_row("本月平台效能第 5 行。", "xhs", "31", "16.3K", "9.5%", "+502", "up", "+6%"),
    ],
    "year": [
        _platform_performance_row("全年平台效能第 1 行。", "wechat", "405", "891.5K", "7.4%", "+18.6K", "up", "+19%"),
        _platform_performance_row("全年平台效能第 2 行。", "zhihu", "349", "600.0K", "9.5%", "+15.2K", "up", "+17%"),
        _platform_performance_row("全年平台效能第 3 行。", "csdn", "295", "346.0K", "6.3%", "+6.9K", "up", "+8%"),
        _platform_performance_row("全年平台效能第 4 行。", "juejin", "227", "240.0K", "11.8%", "+5.9K", "up", "+13%"),
        _platform_performance_row("全年平台效能第 5 行。", "xhs", "275", "183.6K", "15.2%", "+7.3K", "up", "+16%"),
    ],
    "all": [
        _platform_performance_row("累计平台效能第 1 行。", "wechat", "1,565", "8.52M", "6.8%", "+125.8K", "up", "+22%"),
        _platform_performance_row("累计平台效能第 2 行。", "zhihu", "1,298", "5.77M", "7.9%", "+106.0K", "up", "+18%"),
        _platform_performance_row("累计平台效能第 3 行。", "csdn", "1,075", "3.00M", "5.8%", "+44.7K", "up", "+9%"),
        _platform_performance_row("累计平台效能第 4 行。", "juejin", "885", "2.03M", "9.3%", "+35.7K", "up", "+11%"),
        _platform_performance_row("累计平台效能第 5 行。", "xhs", "1,025", "1.53M", "12.2%", "+46.0K", "up", "+14%"),
    ],
}


TAG_ANALYSIS = {
    "_comment": "热门标签云和标签效能分析数据。",
    "cloud": [
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "Python"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "Selenium"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "自动化"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "Obsidian"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "爬虫"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "效率工具"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "Markdown"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "测试"},
        {"_comment": "标签云中的单个标签。这里只返回标签文本，颜色由前端自定。", "label": "Java"},
    ],
    "performance": [
        {
            "_comment": "标签效能分析条目。",
            "label": "Python",
            "valueLabel": "12.5K 阅读",
            "percentage": 92,
        },
        {
            "_comment": "标签效能分析条目。",
            "label": "Selenium",
            "valueLabel": "8.3K 阅读",
            "percentage": 75,
        },
        {
            "_comment": "标签效能分析条目。",
            "label": "Obsidian",
            "valueLabel": "6.7K 阅读",
            "percentage": 60,
        },
        {
            "_comment": "标签效能分析条目。",
            "label": "自动化",
            "valueLabel": "5.9K 阅读",
            "percentage": 54,
        },
    ],
}


def _build_heatmap_payload() -> dict:
    month_labels = ["1月", "2月", "3月", "4月", "5月", "6月"]
    day_patterns = {
        "mon": {"label": "周一", "base": [2, 3, 4, 3]},
        "tue": {"label": "周二", "base": [3, 4, 5, 4]},
        "wed": {"label": "周三", "base": [4, 5, 6, 5]},
        "thu": {"label": "周四", "base": [3, 5, 6, 4]},
        "fri": {"label": "周五", "base": [5, 6, 7, 6]},
        "sat": {"label": "周六", "base": [6, 7, 8, 7]},
        "sun": {"label": "周日", "base": [4, 5, 6, 5]},
    }

    rows = []
    for day_key, config in day_patterns.items():
        values = []
        for month_index in range(len(month_labels)):
            month_boost = month_index // 2
            for week_index, base_value in enumerate(config["base"]):
                seasonal_boost = 1 if month_index in (2, 4) and week_index in (1, 2) else 0
                values.append(base_value + month_boost + seasonal_boost)
        rows.append(
            {
                "_comment": f"{config['label']}在最近 6 个月、共 24 个周槽位中的发文强度。",
                "dayKey": day_key,
                "label": config["label"],
                "values": values,
            }
        )

    return {
        "_comment": "发布活跃度热力图数据。months 是月份标签，rows 是每个星期行的强度值。",
        "subtitle": "基于过去 6 个月的发布频率",
        "months": month_labels,
        "rows": rows,
    }


def build_data_analysis_payload() -> dict:
    periods = deepcopy(PERIOD_ANALYTICS)
    platform_performance = {key: value for key, value in PLATFORM_PERFORMANCE.items() if not key.startswith("_")}
    for period_key, rows in platform_performance.items():
        periods[period_key]["platformPerformance"] = deepcopy(rows)

    return deepcopy(
        {
            "_comment": "数据分析页面伪后端返回。所有以 _comment 开头的字段都是中文说明，前端渲染时应忽略。",
            "page": PAGE,
            "meta": META,
            "dashboard": {
                "_comment": "数据分析页真正的业务数据。",
                "periods": periods,
                "heatmap": _build_heatmap_payload(),
                "topContent": TOP_CONTENT,
                "tags": TAG_ANALYSIS,
            },
        }
    )
