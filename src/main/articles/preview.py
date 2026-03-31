"""Article preview extraction and reading contract."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ArticlePreview:
    """Article preview for UI display."""

    title: str
    status_text: str
    description: str
    path: str
    last_updated: str
    estimated_read_time: str
    content_lines: tuple[str, ...]
    metadata: dict[str, Any]


class PreviewExtractionError(Exception):
    """Error during preview extraction."""

    pass


class ArticlePreviewService:
    """Service for extracting article previews from Markdown files."""

    # Patterns for preview extraction
    _CODE_BLOCK_PATTERN = re.compile(r"(?ms)^```.*?^```")
    _HEADING_PATTERN = re.compile(r"(?m)^(#{1,6})\s+(.+)$")
    _LIST_PATTERN = re.compile(r"(?m)^\s*[-*+]\s+(.+)$")
    _BLOCKQUOTE_PATTERN = re.compile(r"(?m)^\s*>\s*(.+)$")

    # Average reading speed: ~400 characters per minute for Chinese
    _CHARS_PER_MINUTE = 400

    def __init__(self, max_preview_lines: int = 10, max_description_chars: int = 200) -> None:
        self.max_preview_lines = max_preview_lines
        self.max_description_chars = max_description_chars

    def extract_preview(
        self,
        file_path: Path | str,
        vault_root: Path | str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ArticlePreview:
        """Extract preview from a Markdown file.

        Args:
            file_path: Path to the Markdown file
            vault_root: Optional vault root for relative path calculation
            metadata: Optional metadata from article record

        Returns:
            ArticlePreview with extracted content

        Raises:
            PreviewExtractionError: If file cannot be read or parsed
        """
        path = Path(file_path)
        if not path.exists():
            raise PreviewExtractionError(f"File not found: {file_path}")

        try:
            markdown = path.read_text(encoding="utf-8")
        except Exception as e:
            raise PreviewExtractionError(f"Failed to read file: {e}") from e

        relative_path = self._get_relative_path(path, vault_root)
        modified_at = self._get_modified_time(path)

        # Extract content components
        title = self._extract_title(markdown)
        description = self._extract_description(markdown)
        content_lines = self._extract_content_lines(markdown)
        estimated_time = self._estimate_read_time(markdown)

        # Determine status from metadata
        status_text = self._determine_status(metadata)

        return ArticlePreview(
            title=title,
            status_text=status_text,
            description=description,
            path=relative_path,
            last_updated=modified_at,
            estimated_read_time=estimated_time,
            content_lines=content_lines,
            metadata=metadata or {},
        )

    def _extract_title(self, markdown: str) -> str:
        """Extract title from Markdown content."""
        match = self._HEADING_PATTERN.search(markdown)
        if match:
            return match.group(2).strip()

        # Fallback to first non-empty line
        for line in markdown.splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                return stripped[:100]

        return "Untitled"

    def _extract_description(self, markdown: str) -> str:
        """Extract description from Markdown content."""
        # Remove metadata blocks
        clean_content = self._strip_metadata_blocks(markdown)

        # Remove code blocks
        clean_content = self._CODE_BLOCK_PATTERN.sub("", clean_content)

        # Extract first paragraph
        paragraphs = re.split(r"\n\s*\n", clean_content.strip())
        for para in paragraphs:
            # Skip headings
            if para.startswith("#"):
                continue

            # Clean up the paragraph
            text = re.sub(r"[#*`>\[\]]", "", para).strip()
            text = " ".join(text.split())

            if text:
                return text[:self.max_description_chars] + (
                    "..." if len(text) > self.max_description_chars else ""
                )

        return "No description available."

    def _extract_content_lines(self, markdown: str) -> tuple[str, ...]:
        """Extract key content lines for preview."""
        # Remove metadata blocks
        clean_content = self._strip_metadata_blocks(markdown)

        # Remove code blocks for better preview
        preview_content = self._CODE_BLOCK_PATTERN.sub("[代码块]", clean_content)

        lines: list[str] = []
        for line in preview_content.splitlines():
            stripped = line.strip()
            if not stripped:
                continue

            # Keep headings and important content
            if stripped.startswith("#") or stripped.startswith("-") or stripped.startswith("*"):
                # Clean up markdown syntax for display
                clean_line = re.sub(r"^#{1,6}\s+", "", stripped)
                clean_line = re.sub(r"[*_`]", "", clean_line)
                lines.append(clean_line)

                if len(lines) >= self.max_preview_lines:
                    break

            # Also include regular text (max 2 lines)
            elif len([l for l in lines if not l.startswith("-")]) < 2:
                clean_line = re.sub(r"[#*`>\[\]]", "", stripped)
                clean_line = " ".join(clean_line.split())
                if clean_line:
                    lines.append(clean_line)

        return tuple(lines)

    def _estimate_read_time(self, markdown: str) -> str:
        """Estimate read time based on content length."""
        clean_content = self._strip_metadata_blocks(markdown)
        char_count = len(clean_content)

        minutes = max(1, round(char_count / self._CHARS_PER_MINUTE))

        if minutes < 60:
            return f"{minutes} 分钟"
        hours = minutes // 60
        remaining_minutes = minutes % 60
        return f"{hours} 小时 {remaining_minutes} 分钟" if remaining_minutes else f"{hours} 小时"

    def _strip_metadata_blocks(self, markdown: str) -> str:
        """Strip Obsidian metadata blocks from content."""
        pattern = re.compile(r"(?ms)^%%[^\r\n%]+[ \t]*\r?\n.*?\r?\n%%[ \t]*\r?\n")
        return pattern.sub("", markdown).strip()

    def _get_relative_path(self, path: Path, vault_root: Path | str | None) -> str:
        """Get relative path from vault root."""
        if vault_root is None:
            return path.name

        try:
            return path.relative_to(vault_root).as_posix()
        except ValueError:
            return path.name

    def _get_modified_time(self, path: Path) -> str:
        """Get file modification time as ISO string."""
        import datetime

        timestamp = path.stat().st_mtime
        dt = datetime.datetime.fromtimestamp(timestamp, tz=datetime.timezone.utc)
        return dt.astimezone().isoformat()

    def _determine_status(self, metadata: dict[str, Any] | None) -> str:
        """Determine status text from metadata."""
        if metadata is None:
            return "未跟踪"

        status = metadata.get("status", "untracked")
        status_map = {
            "tracked": "已跟踪",
            "untracked": "未跟踪",
            "content_updated": "内容已更新",
            "published": "已发布",
            "draft": "草稿",
            "deleted": "已删除",
            "missing": "文件丢失",
        }

        return status_map.get(status, status)

    def extract_quick_actions(
        self,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], ...]:
        """Extract quick actions for preview drawer."""
        actions = [
            {"id": "edit", "label": "编辑文件"},
            {"id": "copy", "label": "复制路径"},
        ]

        if metadata:
            status = metadata.get("status", "untracked")
            if status == "published":
                actions.append({"id": "publish", "label": "再次发布"})
                actions.append({"id": "export", "label": "导出文件"})
            elif status == "draft":
                actions.append({"id": "publish", "label": "提交草稿"})
            else:
                actions.append({"id": "publish", "label": "立即发布"})

        return tuple(actions)

    def build_preview_response(
        self,
        file_path: Path | str,
        vault_root: Path | str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build complete preview response for API.

        This is the main contract method for downstream consumers.
        """
        preview = self.extract_preview(file_path, vault_root, metadata)
        quick_actions = self.extract_quick_actions(metadata)

        return {
            "title": preview.title,
            "statusText": preview.status_text,
            "description": preview.description,
            "path": preview.path,
            "lastUpdated": preview.last_updated,
            "estimatedReadTime": preview.estimated_read_time,
            "contentLines": list(preview.content_lines),
            "quickActions": list(quick_actions),
            "metadata": preview.metadata,
        }
