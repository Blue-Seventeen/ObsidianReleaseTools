from __future__ import annotations

from copy import deepcopy
from datetime import datetime

from flask import jsonify


def _build_plugin_management_page_data() -> dict:
    """插件管理页面的 mock 数据。

    说明：
    1. 接口真实返回的是合法 JSON，因此不能使用 `//` 或 `/* */` 注释语法。
    2. 为了满足“中文注释说明字段含义”的需求，返回体里保留了 `_comment` 字段。
       前端渲染时会忽略这些 `_comment` 字段。
    3. 同目录还提供了 `plugin_management_page_data.jsonc`，便于直接阅读结构说明。
    """

    return {
        "_comment": "插件管理页面 mock 数据；前端会忽略所有 _comment 字段，它们仅用于说明 JSON 中每段数据的用途。",
        "page": {
            "_comment": "页面头部和通用文案。",
            "title": "插件中心",
            "subtitle": "扩展系统能力，连接更多平台与工具",
            "currentVersionLabel": "当前版本",
            "currentVersionValue": "v2.1.0-stable",
            "installLocalLabel": "安装本地插件",
            "checkUpdateLabel": "检查更新",
            "emptyText": "没有符合当前筛选条件的插件。",
            "loadMoreLabel": "加载更多插件",
        },
        "messages": {
            "_comment": "前端交互提示文案。",
            "loadFailed": "插件管理数据加载失败，请稍后重试。",
            "refreshDone": "已重新拉取插件管理 mock 数据。",
            "saveConfigDone": "配置已保存到本地草稿。",
            "installDone": "插件已安装，可继续配置或启停。",
            "toggleOn": "插件已启用。",
            "toggleOff": "插件已停用。",
            "cloneStarted": "已开始模拟克隆插件仓库。",
            "uploadSelected": "已选择本地插件包，准备模拟安装。",
            "documentationHint": "这里是 mock 页面，文档入口暂不跳转。",
            "createHint": "这里是 mock 页面，创建插件入口仅做交互演示。",
            "checkUpdateHint": "已模拟执行插件更新检查。",
            "uninstallConfirmTemplate": "确定要卸载「{name}」吗？配置数据将被保留。",
            "uninstallDoneTemplate": "已卸载「{name}」。",
        },
        "summary": {
            "_comment": "头部摘要数字，驱动右上角状态条和已安装区右侧状态。",
            "runningCount": 8,
            "pendingUpdateCount": 2,
            "issueCount": 2,
        },
        "installedSection": {
            "_comment": "顶部“已安装插件”区块。",
            "title": "已安装插件",
            "issueLabelTemplate": "{count} 个异常",
            "cards": [
                {
                    "_comment": "单个已安装插件卡片。",
                    "id": "core-publisher",
                    "name": "核心发布引擎",
                    "summary": "v2.1.0 · 系统核心",
                    "icon": "cloud-upload",
                    "iconTone": "gradient",
                    "statusDotTone": "green",
                    "statusLabel": "运行中",
                    "statusTone": "green",
                    "toggleActive": True,
                    "configRef": "core-publisher",
                },
                {
                    "id": "wechat",
                    "name": "微信公众号",
                    "summary": "v1.5.2 → v1.6.0",
                    "icon": "wechat",
                    "iconTone": "green",
                    "topMetaLabel": "有更新",
                    "topMetaTone": "yellow",
                    "statusDotTone": "green",
                    "statusLabel": "运行中",
                    "statusTone": "green",
                    "toggleActive": True,
                    "configRef": "wechat",
                },
                {
                    "id": "zhihu",
                    "name": "知乎专栏",
                    "summary": "v1.3.1 · 最新",
                    "icon": "zhihu",
                    "iconTone": "blue",
                    "statusDotTone": "green",
                    "statusLabel": "运行中",
                    "statusTone": "green",
                    "toggleActive": True,
                    "configRef": "zhihu",
                },
                {
                    "id": "markdown",
                    "name": "Markdown 增强",
                    "summary": "v2.0.0 · 最新",
                    "icon": "document",
                    "iconTone": "orange",
                    "statusDotTone": "gray",
                    "statusLabel": "已停用",
                    "statusTone": "muted",
                    "toggleActive": False,
                    "configRef": "markdown",
                },
            ],
        },
        "marketplaceSection": {
            "_comment": "插件市场区块，包括搜索、排序、分类和卡片列表。",
            "title": "插件市场",
            "searchPlaceholder": "搜索插件...",
            "initialVisibleCount": 6,
            "sortOptions": [
                {"value": "comprehensive", "label": "综合排序"},
                {"value": "updated", "label": "最近更新"},
                {"value": "downloads", "label": "下载最多"},
                {"value": "rating", "label": "评分最高"},
            ],
            "categories": [
                {"value": "all", "label": "全部"},
                {"value": "platform", "label": "平台适配"},
                {"value": "content", "label": "内容处理"},
                {"value": "automation", "label": "自动化"},
                {"value": "third-party", "label": "第三方"},
            ],
            "cards": [
                {
                    "_comment": "单个市场插件卡片。",
                    "id": "csdn-sync",
                    "name": "CSDN 同步助手",
                    "description": "支持代码高亮、图片自动上传、标签同步等能力，适配 CSDN 平台特性。",
                    "icon": "csdn",
                    "iconTone": "red",
                    "badges": [
                        {"label": "官方", "tone": "cyan", "style": "outlined"},
                        {"label": "图文", "tone": "purple", "style": "soft"},
                        {"label": "视频", "tone": "cyan", "style": "soft"},
                        {"label": "文章", "tone": "orange", "style": "soft"},
                        {"label": "资源", "tone": "pink", "style": "soft"},
                    ],
                    "stats": {"downloadsText": "2.4K", "downloads": 2400, "ratingText": "4.8", "rating": 4.8, "versionText": "v1.2.0"},
                    "category": "platform",
                    "updatedAt": "2026-03-10",
                    "installed": False,
                    "configRef": "csdn-sync",
                },
                {
                    "id": "juejin-helper",
                    "name": "掘金发布助手",
                    "description": "支持掘金小册、沸点同步，自动提取封面图，智能分类标签推荐。",
                    "icon": "juejin",
                    "iconTone": "blue",
                    "badges": [
                        {"label": "官方", "tone": "cyan", "style": "outlined"},
                    ],
                    "stats": {"downloadsText": "1.8K", "downloads": 1800, "ratingText": "4.6", "rating": 4.6, "versionText": "v1.1.5"},
                    "category": "platform",
                    "updatedAt": "2026-03-18",
                    "installed": False,
                    "configRef": "juejin-helper",
                },
                {
                    "id": "asset-uploader",
                    "name": "图床自动上传",
                    "description": "自动将 Markdown 中的本地图片上传到图床，支持 GitHub、阿里云、腾讯云等多种存储。",
                    "icon": "image-upload",
                    "iconTone": "orange",
                    "badges": [
                        {"label": "已安装", "tone": "green", "style": "outlined"},
                    ],
                    "stats": {"downloadsText": "5.2K", "downloads": 5200, "ratingText": "4.9", "rating": 4.9, "versionText": "v2.1.3"},
                    "category": "content",
                    "updatedAt": "2026-03-22",
                    "installed": True,
                    "configRef": "asset-uploader",
                },
                {
                    "id": "mail-notify",
                    "name": "邮件自动推送",
                    "description": "发布完成后自动发送邮件通知，支持自定义模板和多人推送。",
                    "icon": "mail",
                    "iconTone": "purple",
                    "badges": [
                        {"label": "社区", "tone": "muted", "style": "solid"},
                    ],
                    "stats": {"downloadsText": "892", "downloads": 892, "ratingText": "4.2", "rating": 4.2, "versionText": "v1.0.8"},
                    "category": "third-party",
                    "updatedAt": "2026-02-28",
                    "installed": False,
                    "configRef": "mail-notify",
                },
                {
                    "id": "smart-tags",
                    "name": "智能标签推荐",
                    "description": "基于内容分析自动推荐标签，支持多平台标签库同步和热度分析。",
                    "icon": "tag",
                    "iconTone": "pink",
                    "badges": [
                        {"label": "社区", "tone": "muted", "style": "solid"},
                    ],
                    "stats": {"downloadsText": "1.2K", "downloads": 1200, "ratingText": "4.5", "rating": 4.5, "versionText": "v1.3.0"},
                    "category": "content",
                    "updatedAt": "2026-03-02",
                    "installed": False,
                    "configRef": "smart-tags",
                },
                {
                    "id": "scheduler",
                    "name": "定时发布调度",
                    "description": "支持 Cron 表达式定时发布，智能选择最佳发布时间，批量队列管理。",
                    "icon": "clock",
                    "iconTone": "yellow",
                    "badges": [
                        {"label": "热门", "tone": "yellow", "style": "outlined"},
                    ],
                    "stats": {"downloadsText": "3.1K", "downloads": 3100, "ratingText": "4.7", "rating": 4.7, "versionText": "v2.0.1"},
                    "category": "automation",
                    "updatedAt": "2026-03-24",
                    "installed": False,
                    "configRef": "scheduler",
                },
            ],
        },
        "developerCallout": {
            "_comment": "底部开发者入口卡片。",
            "title": "开发自己的插件",
            "description": "基于 JavaScript/TypeScript 的插件 SDK，支持自定义发布流程和数据处理。",
            "docLabel": "查看文档",
            "createLabel": "创建插件",
        },
        "pluginConfigs": {
            "_comment": "配置弹窗数据，key 为插件 ID。",
            "core-publisher": {
                "title": "核心发布引擎",
                "version": "v2.1.0",
                "icon": "cloud-upload",
                "iconTone": "gradient",
                "fields": [
                    {"label": "服务标识", "type": "text", "value": "core.publisher.engine", "hint": "系统核心模块标识", "readonly": True},
                    {"label": "运行通道", "type": "text", "value": "stable", "hint": "当前使用稳定通道", "readonly": True},
                ],
                "toggles": [
                    {"id": "autoCover", "label": "自动提取封面", "description": "从文档中自动提取首张图片作为封面", "active": True},
                    {"id": "strictValidation", "label": "严格发布校验", "description": "发布前校验标题、封面、摘要和标签完整性", "active": True},
                ],
                "advancedConfig": {"retryTimes": 3, "timeout": 30000, "concurrent": 2, "imageCompress": True},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "wechat": {
                "title": "微信公众号",
                "version": "v1.5.2",
                "icon": "wechat",
                "iconTone": "green",
                "fields": [
                    {"label": "AppID", "type": "text", "value": "wx3a2b4c5d6e7f8g9h", "hint": "在微信公众号后台获取", "readonly": True},
                    {"label": "AppSecret", "type": "password", "value": "************************", "hint": "用于模拟配置展示", "readonly": False},
                ],
                "toggles": [
                    {"id": "autoCover", "label": "自动提取封面", "description": "从文档中自动选择第一张图片作为封面", "active": True},
                    {"id": "originalDeclaration", "label": "原创声明", "description": "发布时自动声明原创", "active": False},
                ],
                "advancedConfig": {"retryTimes": 3, "timeout": 30000, "concurrent": 2, "imageCompress": True},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "zhihu": {
                "title": "知乎专栏",
                "version": "v1.3.1",
                "icon": "zhihu",
                "iconTone": "blue",
                "fields": [
                    {"label": "专栏 ID", "type": "text", "value": "tech-column-demo", "hint": "模拟的专栏标识", "readonly": True},
                    {"label": "默认话题", "type": "text", "value": "前端工程化", "hint": "发布时默认附带的话题标签", "readonly": False},
                ],
                "toggles": [
                    {"id": "syncComments", "label": "同步评论摘要", "description": "发布成功后同步最近一周评论摘要", "active": False},
                    {"id": "appendReference", "label": "附加参考链接", "description": "在文末自动附加原文参考链接", "active": True},
                ],
                "advancedConfig": {"retryTimes": 2, "timeout": 25000, "concurrent": 1, "imageCompress": False},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "markdown": {
                "title": "Markdown 增强",
                "version": "v2.0.0",
                "icon": "document",
                "iconTone": "orange",
                "fields": [
                    {"label": "渲染模式", "type": "text", "value": "extended", "hint": "启用扩展 Markdown 特性", "readonly": True},
                    {"label": "默认代码主题", "type": "text", "value": "github-dark", "hint": "用于代码块高亮演示", "readonly": False},
                ],
                "toggles": [
                    {"id": "mathjax", "label": "启用公式渲染", "description": "支持 KaTeX / LaTeX 数学公式", "active": True},
                    {"id": "toc", "label": "自动目录", "description": "根据标题结构自动生成目录", "active": False},
                ],
                "advancedConfig": {"retryTimes": 1, "timeout": 15000, "concurrent": 1, "imageCompress": False},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "csdn-sync": {
                "title": "CSDN 同步助手",
                "version": "v1.2.0",
                "icon": "csdn",
                "iconTone": "red",
                "fields": [
                    {"label": "默认专栏", "type": "text", "value": "工程实践", "hint": "模拟的默认投稿专栏", "readonly": False},
                    {"label": "图片上传策略", "type": "text", "value": "auto", "hint": "自动选择站内图床", "readonly": True},
                ],
                "toggles": [
                    {"id": "syncTags", "label": "同步标签", "description": "自动把本地标签映射到 CSDN 标签体系", "active": True},
                    {"id": "appendSource", "label": "附加来源声明", "description": "在文末添加来源说明和版权信息", "active": False},
                ],
                "advancedConfig": {"retryTimes": 2, "timeout": 28000, "concurrent": 2, "imageCompress": True},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "juejin-helper": {
                "title": "掘金发布助手",
                "version": "v1.1.5",
                "icon": "juejin",
                "iconTone": "blue",
                "fields": [
                    {"label": "默认分类", "type": "text", "value": "前端", "hint": "模拟的默认投稿分类", "readonly": False},
                    {"label": "封面模式", "type": "text", "value": "auto-cover", "hint": "优先使用文章首图", "readonly": True},
                ],
                "toggles": [
                    {"id": "syncShortPost", "label": "同步沸点摘要", "description": "在发布完成后自动生成沸点摘要", "active": False},
                    {"id": "topicSuggestion", "label": "智能话题推荐", "description": "根据正文内容推荐掘金话题", "active": True},
                ],
                "advancedConfig": {"retryTimes": 2, "timeout": 26000, "concurrent": 2, "imageCompress": True},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "asset-uploader": {
                "title": "图床自动上传",
                "version": "v2.1.3",
                "icon": "image-upload",
                "iconTone": "orange",
                "fields": [
                    {"label": "默认存储", "type": "text", "value": "GitHub Pages", "hint": "当前 mock 默认图床", "readonly": False},
                    {"label": "上传路径", "type": "text", "value": "/assets/posts/", "hint": "上传成功后的资源目录", "readonly": False},
                ],
                "toggles": [
                    {"id": "renameFile", "label": "自动重命名文件", "description": "按文章与时间戳生成资源文件名", "active": True},
                    {"id": "webp", "label": "优先转为 WebP", "description": "上传前尝试压缩为 WebP 格式", "active": True},
                ],
                "advancedConfig": {"retryTimes": 3, "timeout": 45000, "concurrent": 4, "imageCompress": True},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "mail-notify": {
                "title": "邮件自动推送",
                "version": "v1.0.8",
                "icon": "mail",
                "iconTone": "purple",
                "fields": [
                    {"label": "SMTP 主机", "type": "text", "value": "smtp.example.com", "hint": "mock 邮件服务器地址", "readonly": False},
                    {"label": "默认收件人", "type": "text", "value": "team@example.com", "hint": "用于演示多收件人推送", "readonly": False},
                ],
                "toggles": [
                    {"id": "withSummary", "label": "附带发布摘要", "description": "邮件内附上本次发布的摘要信息", "active": True},
                    {"id": "sendOnFailed", "label": "失败时也发送通知", "description": "发布失败时同步发送告警邮件", "active": False},
                ],
                "advancedConfig": {"retryTimes": 1, "timeout": 20000, "concurrent": 1, "imageCompress": False},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "smart-tags": {
                "title": "智能标签推荐",
                "version": "v1.3.0",
                "icon": "tag",
                "iconTone": "pink",
                "fields": [
                    {"label": "推荐语言", "type": "text", "value": "zh-CN", "hint": "控制标签生成的主要语言", "readonly": False},
                    {"label": "热词来源", "type": "text", "value": "platform-trends", "hint": "基于平台热词生成推荐", "readonly": True},
                ],
                "toggles": [
                    {"id": "syncLibrary", "label": "同步平台标签库", "description": "自动同步各平台热门标签词库", "active": True},
                    {"id": "limitCount", "label": "限制推荐数量", "description": "默认仅推荐前 5 个标签", "active": True},
                ],
                "advancedConfig": {"retryTimes": 1, "timeout": 18000, "concurrent": 1, "imageCompress": False},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
            "scheduler": {
                "title": "定时发布调度",
                "version": "v2.0.1",
                "icon": "clock",
                "iconTone": "yellow",
                "fields": [
                    {"label": "默认时区", "type": "text", "value": "Asia/Shanghai", "hint": "mock 调度默认时区", "readonly": False},
                    {"label": "Cron 模式", "type": "text", "value": "0 9 * * 1-5", "hint": "工作日早上 9 点执行", "readonly": False},
                ],
                "toggles": [
                    {"id": "smartSchedule", "label": "智能发布时间推荐", "description": "根据历史表现推荐发布时间", "active": True},
                    {"id": "retryQueue", "label": "失败重试队列", "description": "发布失败后自动加入重试队列", "active": True},
                ],
                "advancedConfig": {"retryTimes": 5, "timeout": 60000, "concurrent": 3, "imageCompress": False},
                "dangerActionLabel": "卸载插件",
                "saveActionLabel": "保存配置",
            },
        },
        "uploadModal": {
            "_comment": "安装本地插件弹窗所需文案和限制。",
            "title": "安装本地插件",
            "dropzoneTitle": "点击或拖拽上传",
            "dropzoneHint": "支持 .zip, .tar.gz 格式，最大 10MB",
            "gitInstallLabel": "或通过 Git 地址安装",
            "gitPlaceholder": "https://github.com/username/repo.git",
            "cloneLabel": "克隆",
            "cancelLabel": "取消",
            "accept": ".zip,.tar.gz",
            "maxSizeMb": 10,
        },
    }


def register_plugin_management_mock_backend(app) -> None:
    @app.get("/api/mock/plugin-management/page-data")
    def plugin_management_page_data_api():
        payload = deepcopy(_build_plugin_management_page_data())
        payload["requestedAt"] = datetime.now().isoformat(timespec="seconds")
        return jsonify(payload)
