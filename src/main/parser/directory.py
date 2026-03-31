"""Directory rule parsing and matching for article categorization."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class DirectoryTone(str, Enum):
    """Directory tone for UI rendering."""

    DEFAULT = "default"
    ACCENT = "accent"
    SUCCESS = "success"
    WARNING = "warning"
    DANGER = "danger"


@dataclass
class DirectoryRule:
    """Directory rule for default article settings."""

    key: str
    path: str
    name: str
    level: int = 0
    tone: DirectoryTone = DirectoryTone.DEFAULT
    icon: str = "folder"
    badge: str = ""
    cover: str = ""
    prefix: str = ""
    suffix: str = ""
    category_ids: tuple[str, ...] = ()
    apply_to_subfolders: bool = True

    def matches_path(self, relative_path: str) -> bool:
        """Check if a relative path matches this directory rule."""
        path_parts = Path(relative_path).parts
        rule_parts = Path(self.path).parts

        if len(path_parts) < len(rule_parts):
            return False

        return tuple(path_parts[:len(rule_parts)]) == rule_parts

    def get_inherited_rules(self, relative_path: str) -> dict[str, any]:
        """Get inherited settings for a path under this directory."""
        if not self.matches_path(relative_path):
            return {}

        return {
            "cover": self.cover,
            "prefix": self.prefix,
            "suffix": self.suffix,
            "category_ids": self.category_ids,
            "rule_key": self.key,
            "rule_name": self.name,
        }


class DirectoryRuleRegistry:
    """Registry for directory rules with path matching."""

    def __init__(self) -> None:
        self._rules: dict[str, DirectoryRule] = {}
        self._ordered_rules: list[DirectoryRule] = []

    def register(self, rule: DirectoryRule) -> None:
        """Register a directory rule."""
        if rule.key in self._rules:
            raise ValueError(f"Directory rule {rule.key} already registered")

        self._rules[rule.key] = rule
        self._ordered_rules.append(rule)

    def get_rule(self, key: str) -> DirectoryRule | None:
        """Get rule by key."""
        return self._rules.get(key)

    def list_rules(self) -> tuple[DirectoryRule, ...]:
        """List all rules in registration order."""
        return tuple(self._ordered_rules)

    def match_path(self, relative_path: str) -> DirectoryRule | None:
        """Find the most specific matching rule for a path."""
        matching_rules = [
            rule for rule in self._ordered_rules
            if rule.matches_path(relative_path)
        ]

        if not matching_rules:
            return None

        # Return the most specific (longest path) rule
        return max(matching_rules, key=lambda r: len(Path(r.path).parts))

    def get_inherited_settings(self, relative_path: str) -> dict[str, any]:
        """Get inherited settings for a path from matching rules."""
        rule = self.match_path(relative_path)
        if rule is None:
            return {}

        return rule.get_inherited_rules(relative_path)

    def build_folder_tree(
        self,
        base_path: str = "",
    ) -> list[dict[str, any]]:
        """Build folder tree structure for UI rendering."""
        tree: dict[str, dict[str, any]] = {}
        path_to_rule: dict[str, DirectoryRule] = {}

        for rule in self._ordered_rules:
            rule_path = rule.path if base_path == "" else str(Path(base_path) / rule.path)

            path_to_rule[rule_path] = rule
            tree[rule_path] = {
                "path": rule_path,
                "name": rule.name,
                "level": rule.level,
                "tone": rule.tone.value,
                "icon": rule.icon,
                "badge": rule.badge,
                "settings_key": rule.key,
                "count": 0,
            }

        # Build hierarchy
        result: list[dict[str, any]] = []
        sorted_paths = sorted(tree.keys())

        for path in sorted_paths:
            node = tree[path]
            parent_path = str(Path(path).parent)

            if parent_path in tree:
                tree[parent_path].setdefault("child_folders", []).append(node)
            else:
                result.append(node)

        return result


# Built-in directory rule keys
class BuiltinDirectoryKeys:
    """Standard directory rule keys."""

    TECH = "folder-tech"
    LIFE = "folder-life"
    READING = "folder-reading"
    DRAFTS = "folder-drafts"
    PUBLISHED = "folder-published"
    TECH_2024 = "folder-tech-2024"
    TECH_2023 = "folder-tech-2023"


def create_default_registry() -> DirectoryRuleRegistry:
    """Create a default registry with standard directory rules."""
    registry = DirectoryRuleRegistry()

    registry.register(DirectoryRule(
        key=BuiltinDirectoryKeys.TECH,
        path="技术文章",
        name="技术文章",
        level=0,
        tone=DirectoryTone.DEFAULT,
        icon="folder",
    ))

    registry.register(DirectoryRule(
        key=BuiltinDirectoryKeys.LIFE,
        path="生活随笔",
        name="生活随笔",
        level=0,
        tone=DirectoryTone.DEFAULT,
        icon="folder",
    ))

    registry.register(DirectoryRule(
        key=BuiltinDirectoryKeys.READING,
        path="读书笔记",
        name="读书笔记",
        level=0,
        tone=DirectoryTone.DEFAULT,
        icon="folder",
    ))

    registry.register(DirectoryRule(
        key=BuiltinDirectoryKeys.DRAFTS,
        path="__drafts__",
        name="草稿箱",
        level=0,
        tone=DirectoryTone.ACCENT,
        icon="draft",
        badge="平台",
        apply_to_subfolders=False,
    ))

    registry.register(DirectoryRule(
        key=BuiltinDirectoryKeys.PUBLISHED,
        path="__published__",
        name="已发布",
        level=0,
        tone=DirectoryTone.SUCCESS,
        icon="published",
        apply_to_subfolders=False,
    ))

    registry.register(DirectoryRule(
        key=BuiltinDirectoryKeys.TECH_2024,
        path="技术文章/2024",
        name="2024",
        level=1,
        tone=DirectoryTone.DEFAULT,
        icon="folder",
        apply_to_subfolders=True,
    ))

    registry.register(DirectoryRule(
        key=BuiltinDirectoryKeys.TECH_2023,
        path="技术文章/2023",
        name="2023",
        level=1,
        tone=DirectoryTone.DEFAULT,
        icon="folder",
        apply_to_subfolders=True,
    ))

    return registry
