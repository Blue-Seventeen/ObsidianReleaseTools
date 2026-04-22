"""
发布配置 Schema

定义标准字段、扩展字段、平台扩展的数据结构。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from src.main.publish.template_types import TemplateType, FieldType, STANDARD_FIELDS_CONFIG


@dataclass
class FieldOption:
    """字段选项（用于 select、radio 等）"""
    value: str
    label: str
    description: Optional[str] = None


@dataclass
class StandardField:
    """标准字段
    
    插件声明使用哪些标准字段，平台根据声明渲染对应表单。
    """
    
    key: str                    # 字段标识
    enabled: bool = True        # 是否启用
    
    def get_config(self) -> dict:
        """获取字段的完整配置"""
        return STANDARD_FIELDS_CONFIG.get(self.key, {})


@dataclass
class ExtendedField:
    """扩展字段
    
    插件自定义字段，使用平台提供的类型模板渲染。
    """
    
    key: str                            # 字段标识
    label: str                          # 显示标签
    type: TemplateType                  # 模板类型
    placeholder: Optional[str] = None   # 占位文本
    description: Optional[str] = None   # 字段说明
    default: Optional[Any] = None       # 默认值
    required: bool = False              # 是否必填
    
    # 选项类字段（select、radio）
    options: Optional[list[FieldOption]] = None
    dynamic: bool = False               # 是否动态获取选项
    source: Optional[dict] = None       # 动态数据源 {endpoint: "/xxx"}
    
    # 数值类字段
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    
    # 文本类字段
    maxLength: Optional[int] = None
    
    # 标签类字段
    max: Optional[int] = None           # 最大标签数
    
    # 嵌套字段（toggle 的子字段）
    children: Optional[list["ExtendedField"]] = None
    
    def to_dict(self) -> dict:
        """转换为字典"""
        result = {
            "key": self.key,
            "label": self.label,
            "type": self.type.value if isinstance(self.type, TemplateType) else self.type,
        }
        
        if self.placeholder:
            result["placeholder"] = self.placeholder
        if self.description:
            result["description"] = self.description
        if self.default is not None:
            result["default"] = self.default
        if self.required:
            result["required"] = self.required
        if self.options:
            result["options"] = [
                {"value": o.value, "label": o.label, **({"description": o.description} if o.description else {})}
                for o in self.options
            ]
        if self.dynamic:
            result["dynamic"] = self.dynamic
        if self.source:
            result["source"] = self.source
        if self.maxLength is not None:
            result["maxLength"] = self.maxLength
        if self.max is not None:
            result["max"] = self.max
        if self.children:
            result["children"] = [c.to_dict() for c in self.children]
            
        return result


@dataclass
class PlatformExtension:
    """平台扩展设置
    
    平台侧额外提供的增强功能，针对每次发布单独配置。
    """
    
    key: str                            # 字段标识
    label: str                          # 显示标签
    type: TemplateType                  # 模板类型
    description: Optional[str] = None   # 字段说明
    placeholder: Optional[str] = None   # 占位文本
    default: Optional[Any] = None       # 默认值
    enabled: bool = True                # 是否启用此扩展
    
    def to_dict(self) -> dict:
        """转换为字典"""
        result = {
            "key": self.key,
            "label": self.label,
            "type": self.type.value if isinstance(self.type, TemplateType) else self.type,
            "enabled": self.enabled,
        }
        
        if self.description:
            result["description"] = self.description
        if self.placeholder:
            result["placeholder"] = self.placeholder
        if self.default is not None:
            result["default"] = self.default
            
        return result


@dataclass
class PublishConfig:
    """发布配置
    
    包含标准字段、扩展字段、平台扩展的完整配置。
    """
    
    # 标准字段（插件声明使用哪些）
    standard_fields: list[str] = field(default_factory=list)
    
    # 扩展字段（插件自定义）
    extended_fields: list[ExtendedField] = field(default_factory=list)
    
    # 是否启用平台扩展
    enable_platform_extensions: bool = True
    
    def get_standard_fields_config(self) -> list[dict]:
        """获取标准字段的完整配置列表"""
        result = []
        for key in self.standard_fields:
            config = STANDARD_FIELDS_CONFIG.get(key)
            if config:
                result.append(config)
        return result
    
    def get_extended_fields_config(self) -> list[dict]:
        """获取扩展字段的配置列表"""
        return [f.to_dict() for f in self.extended_fields]
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "standardFields": self.get_standard_fields_config(),
            "extendedFields": self.get_extended_fields_config(),
            "enablePlatformExtensions": self.enable_platform_extensions,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "PublishConfig":
        """从字典创建"""
        standard_fields = data.get("standardFields", [])
        
        extended_fields = []
        for f in data.get("extendedFields", []):
            field_type = f.get("type", "text")
            if isinstance(field_type, str):
                try:
                    field_type = TemplateType(field_type)
                except ValueError:
                    field_type = TemplateType.TEXT
            
            options = None
            if f.get("options"):
                options = [FieldOption(
                    value=o.get("value", ""),
                    label=o.get("label", ""),
                    description=o.get("description"),
                ) for o in f.get("options", [])]
            
            children = None
            if f.get("children"):
                children = []
                for c in f.get("children", []):
                    child_type = c.get("type", "text")
                    if isinstance(child_type, str):
                        try:
                            child_type = TemplateType(child_type)
                        except ValueError:
                            child_type = TemplateType.TEXT
                    children.append(ExtendedField(
                        key=c.get("key", ""),
                        label=c.get("label", ""),
                        type=child_type,
                        placeholder=c.get("placeholder"),
                        description=c.get("description"),
                        default=c.get("default"),
                        required=c.get("required", False),
                    ))
            
            extended_fields.append(ExtendedField(
                key=f.get("key", ""),
                label=f.get("label", ""),
                type=field_type,
                placeholder=f.get("placeholder"),
                description=f.get("description"),
                default=f.get("default"),
                required=f.get("required", False),
                options=options,
                dynamic=f.get("dynamic", False),
                source=f.get("source"),
                maxLength=f.get("maxLength"),
                max=f.get("max"),
                children=children,
            ))
        
        return cls(
            standard_fields=standard_fields,
            extended_fields=extended_fields,
            enable_platform_extensions=data.get("enablePlatformExtensions", True),
        )
