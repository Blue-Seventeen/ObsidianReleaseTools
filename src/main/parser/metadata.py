from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


DEFAULT_METADATA_MARKER = "Hack3rxReleaseTools"
DEFAULT_MARKER_VERSION = 1

# 资源类型枚举
RESOURCE_TYPE_PRIVATE = "private"  # 私密资源
RESOURCE_TYPE_LOCAL = "local"      # 本地资源
RESOURCE_TYPE_PUBLIC = "public"    # 公开资源
RESOURCE_TYPE_PAID = "paid"        # 付费资源

VALID_RESOURCE_TYPES = {
    RESOURCE_TYPE_PRIVATE,
    RESOURCE_TYPE_LOCAL,
    RESOURCE_TYPE_PUBLIC,
    RESOURCE_TYPE_PAID,
}


@dataclass
class TagRecord:
    """用户自定义标签"""
    name: str
    tone: str = "purple"  # purple, cyan, pink, default

    @classmethod
    def from_dict(cls, payload: dict[str, Any] | str) -> "TagRecord":
        if isinstance(payload, str):
            return cls(name=payload)
        return cls(
            name=str(payload.get("name", "")),
            tone=str(payload.get("tone", "purple")),
        )

    def to_dict(self) -> dict[str, str]:
        return {"name": self.name, "tone": self.tone}


@dataclass
class PublishedPlatformRecord:
    """Published platform mapping stored inside the metadata block."""

    plugin_id: str
    account_id: str
    platform_article_id: str | None = None
    status: str | None = None

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PublishedPlatformRecord":
        return cls(
            plugin_id=str(payload.get("plugin_id", "")),
            account_id=str(payload.get("account_id", "")),
            platform_article_id=(
                None
                if payload.get("platform_article_id") is None
                else str(payload.get("platform_article_id"))
            ),
            status=None if payload.get("status") is None else str(payload.get("status")),
        )

    def to_dict(self) -> dict[str, str]:
        payload = {
            "plugin_id": self.plugin_id,
            "account_id": self.account_id,
        }

        if self.platform_article_id is not None:
            payload["platform_article_id"] = self.platform_article_id

        if self.status is not None:
            payload["status"] = self.status

        return payload


@dataclass
class MetadataBlock:
    """Structured data stored in the Obsidian comment block."""

    marker_name: str = DEFAULT_METADATA_MARKER
    marker_version: int = DEFAULT_MARKER_VERSION
    article_id: str | None = None
    content_md5: str | None = None
    published_platforms: list[PublishedPlatformRecord] = field(default_factory=list)
    # 新增字段：用户自定义标签
    tags: list[TagRecord] = field(default_factory=list)
    # 新增字段：资源类型 (private/local/public/paid)
    resource_type: str = RESOURCE_TYPE_LOCAL
    # 新增字段：付费金额（仅当 resource_type == paid 时有效）
    paid_price: float | None = None

    @classmethod
    def from_payload(
        cls,
        payload: dict[str, Any],
        marker_name: str = DEFAULT_METADATA_MARKER,
    ) -> "MetadataBlock":
        published_platforms_payload = payload.get("published_platforms", [])
        if not isinstance(published_platforms_payload, list):
            raise ValueError("published_platforms must be a list")

        # 解析用户自定义标签
        tags_payload = payload.get("tags", [])
        if not isinstance(tags_payload, list):
            tags_payload = []
        tags = [TagRecord.from_dict(item) for item in tags_payload]

        # 解析资源类型
        resource_type = str(payload.get("resource_type", RESOURCE_TYPE_LOCAL))
        if resource_type not in VALID_RESOURCE_TYPES:
            resource_type = RESOURCE_TYPE_LOCAL

        # 解析付费金额
        paid_price = payload.get("paid_price")
        if paid_price is not None:
            try:
                paid_price = float(paid_price)
            except (ValueError, TypeError):
                paid_price = None

        return cls(
            marker_name=marker_name,
            marker_version=int(payload.get("marker_version", DEFAULT_MARKER_VERSION)),
            article_id=(
                None if payload.get("article_id") in (None, "") else str(payload.get("article_id"))
            ),
            content_md5=(
                None
                if payload.get("content_md5") in (None, "")
                else str(payload.get("content_md5"))
            ),
            published_platforms=[
                PublishedPlatformRecord.from_dict(item)
                for item in published_platforms_payload
                if isinstance(item, dict)
            ],
            tags=tags,
            resource_type=resource_type,
            paid_price=paid_price,
        )

    def to_payload(self) -> dict[str, Any]:
        payload = {
            "marker_version": self.marker_version,
            "article_id": self.article_id,
            "content_md5": self.content_md5,
            "published_platforms": [item.to_dict() for item in self.published_platforms],
            "tags": [item.to_dict() if isinstance(item, TagRecord) else item for item in self.tags],
            "resource_type": self.resource_type,
        }

        # 仅当付费资源时才写入金额
        if self.resource_type == RESOURCE_TYPE_PAID and self.paid_price is not None:
            payload["paid_price"] = self.paid_price

        return payload
