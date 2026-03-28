from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


DEFAULT_METADATA_MARKER = "Hack3rxReleaseTools"
DEFAULT_MARKER_VERSION = 1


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

    @classmethod
    def from_payload(
        cls,
        payload: dict[str, Any],
        marker_name: str = DEFAULT_METADATA_MARKER,
    ) -> "MetadataBlock":
        published_platforms_payload = payload.get("published_platforms", [])
        if not isinstance(published_platforms_payload, list):
            raise ValueError("published_platforms must be a list")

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
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "marker_version": self.marker_version,
            "article_id": self.article_id,
            "content_md5": self.content_md5,
            "published_platforms": [item.to_dict() for item in self.published_platforms],
        }
