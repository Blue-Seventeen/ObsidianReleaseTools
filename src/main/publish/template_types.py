"""
类型模板枚举

定义发布配置中使用的所有字段类型和模板类型。
"""

from enum import Enum


class TemplateType(str, Enum):
    """类型模板枚举
    
    平台提供的标准模板类型，用于渲染发布配置表单。
    """
    
    # 文本类
    TEXT = "text"               # 单行文本输入
    TEXTAREA = "textarea"       # 多行文本输入
    NUMBER = "number"           # 数字输入
    
    # 选择类
    SELECT = "select"           # 单选下拉框
    MULTI_SELECT = "multi-select"  # 多选下拉框
    RADIO = "radio"             # 单选按钮组
    
    # 开关类
    TOGGLE = "toggle"           # 开关控件
    
    # 媒体类
    IMAGE = "image"             # 图片上传
    
    # 标签类
    TAG_INPUT = "tag-input"     # 标签输入器
    
    # 展示类
    INFO_BLOCK = "info-block"   # 信息展示块
    
    # 时间类
    DATETIME = "datetime"       # 日期时间选择


class FieldType(str, Enum):
    """字段类型枚举
    
    标准字段类型，插件声明使用哪些标准字段。
    """
    
    TITLE = "title"             # 标题
    COVER = "cover"             # 封面图片
    DIGEST = "digest"           # 摘要
    CATEGORY = "category"       # 分类/分组
    TAGS = "tags"               # 标签
    COMMENTS = "comments"       # 开启评论
    VISIBILITY = "visibility"   # 可见性
    ORIGINAL_URL = "original_url"  # 原文链接


# 标准字段定义
STANDARD_FIELDS_CONFIG: dict[str, dict] = {
    "title": {
        "key": "title",
        "label": "文章标题",
        "type": TemplateType.TEXT,
        "placeholder": "默认使用文件名",
        "description": "发布后显示的文章标题",
    },
    "cover": {
        "key": "cover",
        "label": "封面图片",
        "type": TemplateType.IMAGE,
        "description": "文章封面图片，建议尺寸 900x500",
    },
    "digest": {
        "key": "digest",
        "label": "文章摘要",
        "type": TemplateType.TEXTAREA,
        "placeholder": "可选，默认截取正文前 120 字",
        "description": "文章简介，显示在列表页",
        "maxLength": 200,
    },
    "category": {
        "key": "category",
        "label": "文章分类",
        "type": TemplateType.SELECT,
        "description": "选择文章所属分类",
        "dynamic": True,
        "source": {"endpoint": "/categories"},
    },
    "tags": {
        "key": "tags",
        "label": "文章标签",
        "type": TemplateType.TAG_INPUT,
        "description": "添加标签便于读者发现",
        "max": 5,
    },
    "comments": {
        "key": "comments",
        "label": "开启评论",
        "type": TemplateType.TOGGLE,
        "default": True,
        "description": "允许读者评论互动",
    },
    "visibility": {
        "key": "visibility",
        "label": "可见范围",
        "type": TemplateType.RADIO,
        "default": "public",
        "options": [
            {"value": "public", "label": "公开"},
            {"value": "private", "label": "私密"},
            {"value": "followers", "label": "仅粉丝可见"},
        ],
    },
    "original_url": {
        "key": "original_url",
        "label": "原文链接",
        "type": TemplateType.TEXT,
        "placeholder": "https://...",
        "description": "转载文章请填写原文链接",
    },
}


# 平台扩展设置定义
PLATFORM_EXTENSIONS_CONFIG: dict[str, dict] = {
    "scheduledPublish": {
        "key": "scheduledPublish",
        "label": "定时发布",
        "type": TemplateType.DATETIME,
        "description": "设置在指定时间自动发布（即使目标平台不支持定时）",
        "enabled": True,
    },
    "contentPrefix": {
        "key": "contentPrefix",
        "label": "内容前缀",
        "type": TemplateType.TEXTAREA,
        "description": "此内容会原样插入到发布内容之前",
        "placeholder": "例如：> 本文首发于我的博客\n\n",
        "enabled": True,
    },
    "contentSuffix": {
        "key": "contentSuffix",
        "label": "内容后缀",
        "type": TemplateType.TEXTAREA,
        "description": "此内容会原样插入到发布内容之后",
        "placeholder": "例如：\n\n---\n> 关注我获取更多内容",
        "enabled": True,
    },
}
