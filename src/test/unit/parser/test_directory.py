"""Tests for directory rule parsing and matching."""

import pytest

from src.main.parser.directory import (
    BuiltinDirectoryKeys,
    DirectoryRule,
    DirectoryRuleRegistry,
    DirectoryTone,
    create_default_registry,
)


class TestDirectoryRule:
    """Test DirectoryRule behavior."""

    def test_matches_path_exact(self) -> None:
        rule = DirectoryRule(
            key="test",
            path="技术文章",
            name="技术文章",
        )
        assert rule.matches_path("技术文章") is True
        assert rule.matches_path("技术文章/") is True

    def test_matches_path_nested(self) -> None:
        rule = DirectoryRule(
            key="test",
            path="技术文章/2024",
            name="2024",
        )
        assert rule.matches_path("技术文章/2024") is True
        assert rule.matches_path("技术文章/2024/React.md") is True
        assert rule.matches_path("技术文章/2024/") is True

    def test_matches_path_no_match(self) -> None:
        rule = DirectoryRule(
            key="test",
            path="技术文章/2024",
            name="2024",
        )
        assert rule.matches_path("技术文章") is False
        assert rule.matches_path("技术文章/2023") is False
        assert rule.matches_path("读书笔记") is False

    def test_get_inherited_rules(self) -> None:
        rule = DirectoryRule(
            key="test",
            path="技术文章",
            name="技术文章",
            prefix="技术前缀",
            suffix="技术后缀",
            category_ids=("cat-frontend", "cat-backend"),
        )

        inherited = rule.get_inherited_rules("技术文章/2024/test.md")
        assert inherited["prefix"] == "技术前缀"
        assert inherited["suffix"] == "技术后缀"
        assert inherited["category_ids"] == ("cat-frontend", "cat-backend")

    def test_get_inherited_rules_no_match(self) -> None:
        rule = DirectoryRule(
            key="test",
            path="技术文章",
            name="技术文章",
        )
        assert rule.get_inherited_rules("读书笔记/test.md") == {}


class TestDirectoryRuleRegistry:
    """Test DirectoryRuleRegistry behavior."""

    def test_register_and_get_rule(self) -> None:
        registry = DirectoryRuleRegistry()
        rule = DirectoryRule(
            key="test-rule",
            path="测试",
            name="测试",
        )

        registry.register(rule)
        assert registry.get_rule("test-rule") is rule
        assert registry.get_rule("non-existent") is None

    def test_register_duplicate_key_raises(self) -> None:
        registry = DirectoryRuleRegistry()
        rule1 = DirectoryRule(key="test", path="a", name="A")
        rule2 = DirectoryRule(key="test", path="b", name="B")

        registry.register(rule1)
        with pytest.raises(ValueError, match="already registered"):
            registry.register(rule2)

    def test_list_rules(self) -> None:
        registry = DirectoryRuleRegistry()
        rule1 = DirectoryRule(key="r1", path="a", name="A")
        rule2 = DirectoryRule(key="r2", path="b", name="B")

        registry.register(rule1)
        registry.register(rule2)

        assert registry.list_rules() == (rule1, rule2)

    def test_match_path_returns_most_specific(self) -> None:
        registry = DirectoryRuleRegistry()
        registry.register(DirectoryRule(key="general", path="技术文章", name="技术"))
        registry.register(DirectoryRule(key="specific", path="技术文章/2024", name="2024"))

        match = registry.match_path("技术文章/2024/test.md")
        assert match is not None
        assert match.key == "specific"

    def test_match_path_returns_none_when_no_match(self) -> None:
        registry = DirectoryRuleRegistry()
        registry.register(DirectoryRule(key="tech", path="技术文章", name="技术"))

        assert registry.match_path("读书笔记/test.md") is None

    def test_get_inherited_settings(self) -> None:
        registry = DirectoryRuleRegistry()
        registry.register(DirectoryRule(
            key="tech",
            path="技术文章",
            name="技术",
            prefix="前缀",
            category_ids=("cat-frontend",),
        ))

        settings = registry.get_inherited_settings("技术文章/2024/test.md")
        assert settings["prefix"] == "前缀"
        assert settings["category_ids"] == ("cat-frontend",)

    def test_build_folder_tree(self) -> None:
        registry = DirectoryRuleRegistry()
        registry.register(DirectoryRule(
            key="parent",
            path="技术文章",
            name="技术文章",
            level=0,
        ))
        registry.register(DirectoryRule(
            key="child",
            path="技术文章/2024",
            name="2024",
            level=1,
        ))

        tree = registry.build_folder_tree()
        assert len(tree) == 1
        assert tree[0]["name"] == "技术文章"
        assert "child_folders" in tree[0]
        assert len(tree[0]["child_folders"]) == 1
        assert tree[0]["child_folders"][0]["name"] == "2024"


class TestDefaultRegistry:
    """Test default registry creation."""

    def test_default_registry_has_standard_rules(self) -> None:
        registry = create_default_registry()

        assert registry.get_rule(BuiltinDirectoryKeys.TECH) is not None
        assert registry.get_rule(BuiltinDirectoryKeys.LIFE) is not None
        assert registry.get_rule(BuiltinDirectoryKeys.READING) is not None
        assert registry.get_rule(BuiltinDirectoryKeys.DRAFTS) is not None
        assert registry.get_rule(BuiltinDirectoryKeys.PUBLISHED) is not None

    def test_default_registry_tones(self) -> None:
        registry = create_default_registry()

        drafts = registry.get_rule(BuiltinDirectoryKeys.DRAFTS)
        assert drafts.tone == DirectoryTone.ACCENT

        published = registry.get_rule(BuiltinDirectoryKeys.PUBLISHED)
        assert published.tone == DirectoryTone.SUCCESS

    def test_default_registry_virtual_folders(self) -> None:
        registry = create_default_registry()

        drafts = registry.get_rule(BuiltinDirectoryKeys.DRAFTS)
        assert drafts.path == "__drafts__"
        assert drafts.apply_to_subfolders is False

        published = registry.get_rule(BuiltinDirectoryKeys.PUBLISHED)
        assert published.path == "__published__"
        assert published.apply_to_subfolders is False
