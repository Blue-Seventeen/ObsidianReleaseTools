"""Shared accessors for repository context across modules.

This module provides convenient accessors for different modules to consume
the current repository context without direct dependency on the selector.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from .selector import get_selector

if TYPE_CHECKING:
    from .context import RepoContext


class RepoContextAccessor:
    """Base class for repository context accessors.

    This class provides common functionality for all accessors and ensures
    consistent access to the repository context.
    """

    def __init__(self, module_name: str):
        """Initialize accessor with module name for debugging."""
        self.module_name = module_name

    def _get_context(self) -> RepoContext:
        """Get the current repository context."""
        selector = get_selector()
        return selector.get_context()

    def _require_context(self) -> RepoContext:
        """Get context or raise descriptive error."""
        try:
            return self._get_context()
        except RuntimeError as e:
            raise RuntimeError(f"{self.module_name} requires active repository context: {e}")


class ArticlesAccessor(RepoContextAccessor):
    """Accessor for articles module (P3-L3)."""

    def __init__(self):
        super().__init__("ArticlesService")

    def get_article_repository_path(self) -> str:
        """Get path for article repository operations."""
        context = self._require_context()
        return context.repo_root

    def get_runtime_db_path(self) -> str:
        """Get runtime database path for article operations."""
        return self._require_context().runtime_db_path

    def get_repository_id(self) -> str:
        """Get current repository ID."""
        return self._require_context().repo_id


class PublishAccessor(RepoContextAccessor):
    """Accessor for publish module (P3-L5)."""

    def __init__(self):
        super().__init__("PublishService")

    def get_runtime_db_path(self) -> str:
        """Get runtime database path for publish operations."""
        return self._require_context().runtime_db_path

    def get_repository_root(self) -> str:
        """Get repository root path."""
        return self._require_context().repo_root

    def get_repository_fingerprint(self) -> str:
        """Get repository fingerprint for task correlation."""
        return self._require_context().repo_fingerprint

    def get_attachment_root(self) -> str:
        """Get attachment root path."""
        context = self._require_context()
        default_attachment_root = Path(context.repo_root) / "attachments"
        if default_attachment_root.exists():
            return str(default_attachment_root)
        return context.attachment_root


class AnalyticsAccessor(RepoContextAccessor):
    """Accessor for analytics module (P3-L6)."""

    def __init__(self):
        super().__init__("AnalyticsService")

    def get_runtime_db_path(self) -> str:
        """Get runtime database path for analytics operations."""
        return self._require_context().runtime_db_path

    def get_repository_info(self) -> dict[str, Any]:
        """Get repository information for analytics context."""
        context = self._require_context()
        return {
            "repo_id": context.repo_id,
            "repo_root": context.repo_root,
            "repo_fingerprint": context.repo_fingerprint,
            "source": context.source,
        }


class AccountsAccessor(RepoContextAccessor):
    """Accessor for accounts module with repository context (P5-L4)."""

    def __init__(self):
        super().__init__("AccountService")

    def get_repository_context_for_stats(self) -> dict[str, Any]:
        """Get repository context for account statistics (current repository口径)."""
        context = self._require_context()
        return {
            "repo_id": context.repo_id,
            "repo_root": context.repo_root,
            "repo_fingerprint": context.repo_fingerprint,
        }

    def get_repository_publish_records_path(self) -> str:
        """Get path to publish records for current repository."""
        return self._require_context().runtime_db_path


class SystemAccessor(RepoContextAccessor):
    """Accessor for system-level operations that need repository context."""

    def __init__(self):
        super().__init__("SystemService")

    def is_repository_active(self) -> bool:
        """Check if a repository is currently active."""
        selector = get_selector()
        return selector.is_context_active()

    def get_context_summary(self) -> dict[str, Any]:
        """Get summary of current context for debugging."""
        try:
            context = self._require_context()
            return {
                "module": self.module_name,
                "repo_id": context.repo_id,
                "repo_root": context.repo_root,
                "source": context.source,
                "is_valid": context.validate(),
            }
        except RuntimeError:
            return {
                "module": self.module_name,
                "error": "No active repository context",
            }


# Convenience instances for direct use
articles_accessor = ArticlesAccessor()
publish_accessor = PublishAccessor()
analytics_accessor = AnalyticsAccessor()
accounts_accessor = AccountsAccessor()
system_accessor = SystemAccessor()
