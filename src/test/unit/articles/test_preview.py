"""Tests for article preview extraction."""

import pytest

from src.main.articles.preview import (
    ArticlePreview,
    ArticlePreviewService,
    PreviewExtractionError,
)


class TestArticlePreviewService:
    """Test ArticlePreviewService behavior."""

    def test_extract_preview_from_file(self, tmp_path) -> None:
        service = ArticlePreviewService()
        test_file = tmp_path / "test.md"
        test_file.write_text(
            "# 测试文章\n\n"
            "这是一篇测试文章的描述内容，"
            "应该能够被正确提取出来作为预览使用。\n\n"
            "## 第一部分\n"
            "- 条目一\n"
            "- 条目二\n",
            encoding="utf-8",
        )

        preview = service.extract_preview(test_file, tmp_path)

        assert preview.title == "测试文章"
        assert "测试文章的描述内容" in preview.description
        assert "第一部分" in preview.content_lines or "条目一" in preview.content_lines
        assert preview.path == "test.md"
        assert preview.estimated_read_time.endswith("分钟")

    def test_extract_preview_with_metadata_block(self, tmp_path) -> None:
        service = ArticlePreviewService()
        test_file = tmp_path / "test.md"
        test_file.write_text(
            "%%Hack3rxReleaseTools\n"
            '{"article_id": "art-123"}\n'
            "%%\n\n"
            "# 文章标题\n\n"
            "正文描述内容。\n",
            encoding="utf-8",
        )

        preview = service.extract_preview(
            test_file,
            tmp_path,
            metadata={"status": "tracked", "article_id": "art-123"},
        )

        assert preview.title == "文章标题"
        assert "正文描述内容" in preview.description
        assert preview.status_text == "已跟踪"
        assert preview.metadata["article_id"] == "art-123"

    def test_extract_preview_nonexistent_file_raises(self, tmp_path) -> None:
        service = ArticlePreviewService()

        with pytest.raises(PreviewExtractionError, match="File not found"):
            service.extract_preview(tmp_path / "nonexistent.md")

    def test_extract_title_from_heading(self) -> None:
        service = ArticlePreviewService()
        assert service._extract_title("# 标题") == "标题"
        assert service._extract_title("## 二级标题") == "二级标题"

    def test_extract_title_fallback_to_first_line(self) -> None:
        service = ArticlePreviewService()
        assert service._extract_title("无标题文档\n内容") == "无标题文档"

    def test_extract_description_removes_metadata(self) -> None:
        service = ArticlePreviewService()
        markdown = (
            "%%Hack3rxReleaseTools\n"
            '{"article_id": "test"}\n'
            "%%\n\n"
            "这是第一段描述。\n\n"
            "这是第二段。\n"
        )

        description = service._extract_description(markdown)
        assert "这是第一段描述" in description
        assert '{"article_id": "test"}' not in description

    def test_extract_description_truncates_long_content(self) -> None:
        service = ArticlePreviewService(max_description_chars=50)
        long_text = "这是一段很长的描述内容，" * 10

        markdown = f"# 标题\n\n{long_text}\n"
        description = service._extract_description(markdown)

        assert len(description) <= 53  # 50 + "..."

    def test_extract_content_lines_includes_headings(self) -> None:
        service = ArticlePreviewService()
        markdown = "# 标题\n\n## 副标题\n\n内容\n"

        lines = service._extract_content_lines(markdown)
        assert "标题" in lines or "副标题" in lines

    def test_extract_content_lines_excludes_code_blocks(self) -> None:
        service = ArticlePreviewService()
        markdown = (
            "# 标题\n\n"
            "```python\n"
            "code here\n"
            "```\n\n"
            "## 副标题\n"
        )

        lines = service._extract_content_lines(markdown)
        assert any("标题" in line or "副标题" in line for line in lines)
        assert not any("code here" in line for line in lines)

    def test_estimate_read_time(self) -> None:
        service = ArticlePreviewService()

        # Short content
        assert service._estimate_read_time("# 标题\n") == "1 分钟"

        # Long content (about 800 chars = ~2 minutes)
        long_content = "# 标题\n\n" + "内容 " * 400
        time = service._estimate_read_time(long_content)
        assert "分钟" in time

    def test_determine_status(self) -> None:
        service = ArticlePreviewService()

        assert service._determine_status(None) == "未跟踪"
        assert service._determine_status({}) == "未跟踪"
        assert service._determine_status({"status": "tracked"}) == "已跟踪"
        assert service._determine_status({"status": "published"}) == "已发布"
        assert service._determine_status({"status": "draft"}) == "草稿"
        assert service._determine_status({"status": "content_updated"}) == "内容已更新"

    def test_extract_quick_actions(self) -> None:
        service = ArticlePreviewService()

        actions = service.extract_quick_actions()
        assert len(actions) >= 2
        assert any(a["id"] == "edit" for a in actions)
        assert any(a["id"] == "copy" for a in actions)

    def test_extract_quick_actions_for_published(self) -> None:
        service = ArticlePreviewService()

        actions = service.extract_quick_actions({"status": "published"})
        assert any(a["id"] == "export" for a in actions)
        assert any(a["label"] == "再次发布" for a in actions)

    def test_extract_quick_actions_for_draft(self) -> None:
        service = ArticlePreviewService()

        actions = service.extract_quick_actions({"status": "draft"})
        assert any(a["label"] == "提交草稿" for a in actions)

    def test_build_preview_response(self, tmp_path) -> None:
        service = ArticlePreviewService()
        test_file = tmp_path / "test.md"
        test_file.write_text("# 测试\n\n内容。\n", encoding="utf-8")

        response = service.build_preview_response(
            test_file,
            tmp_path,
            metadata={"status": "tracked"},
        )

        assert "title" in response
        assert "statusText" in response
        assert "description" in response
        assert "path" in response
        assert "lastUpdated" in response
        assert "estimatedReadTime" in response
        assert "contentLines" in response
        assert "quickActions" in response
        assert "metadata" in response

        assert response["title"] == "测试"
        assert response["statusText"] == "已跟踪"

    def test_get_relative_path_with_vault_root(self, tmp_path) -> None:
        service = ArticlePreviewService()
        file_path = tmp_path / "subdir" / "test.md"

        relative = service._get_relative_path(file_path, tmp_path)
        assert relative == "subdir/test.md"

    def test_get_relative_path_without_vault_root(self, tmp_path) -> None:
        service = ArticlePreviewService()
        file_path = tmp_path / "test.md"

        relative = service._get_relative_path(file_path, None)
        assert relative == "test.md"

    def test_strip_metadata_blocks(self) -> None:
        service = ArticlePreviewService()
        markdown = (
            "%%Hack3rxReleaseTools\n"
            '{"key": "value"}\n'
            "%%\n\n"
            "# 真实标题\n\n"
            "内容\n"
        )

        cleaned = service._strip_metadata_blocks(markdown)
        assert "真实标题" in cleaned
        assert "Hack3rxReleaseTools" not in cleaned
        assert '{"key": "value"}' not in cleaned
