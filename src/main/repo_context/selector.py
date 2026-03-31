"""Runtime database selector for repository-specific operations."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Mapping, Optional

from .context import RepoContext


class RuntimeDBSelector:
    """Runtime database selector that manages current active repository context.

    This class provides a unified interface for accessing repository-specific
    runtime databases. It follows the priority order:
    1. Explicit override (for special operations)
    2. Shared active context (normal operations)
    3. Legacy fallback (compatibility only)
    """

    def __init__(self) -> None:
        # Current active context (shared across the application)
        self._active_context: Optional[RepoContext] = None

        # Explicit override context (temporary use)
        self._override_context: Optional[RepoContext] = None

        # Context lock for thread safety
        self._context_lock = False

    @property
    def active_context(self) -> Optional[RepoContext]:
        """Get the current active context (read-only)."""
        return self._active_context

    def set_active_context(self, context: RepoContext) -> None:
        """Set the current active repository context."""
        if self._context_lock:
            raise RuntimeError("Context is locked and cannot be modified")

        self._active_context = context
        self._active_context.is_active = True

    def clear_active_context(self) -> None:
        """Clear the current active context."""
        if self._context_lock:
            raise RuntimeError("Context is locked and cannot be modified")

        if self._active_context:
            self._active_context.is_active = False
        self._active_context = None

    @contextmanager
    def override_context(self, context: RepoContext):
        """Temporarily override the active context using context manager."""
        # Save previous context
        previous_context = self._override_context
        previous_active = self._active_context

        # Set override context
        self._override_context = context
        self._context_lock = True

        try:
            yield
        finally:
            # Restore previous state
            self._override_context = previous_context
            self._context_lock = False

    @contextmanager
    def explicit_context(self, repo_root: str | Path, repo_id: str | None = None):
        """Create and use explicit context using context manager."""
        context = RepoContext.from_explicit(repo_root, repo_id)
        with self.override_context(context):
            yield

    def get_runtime_db_path(self) -> str:
        """Get the runtime database path for current context.

        Returns:
            Path to the runtime database file

        Raises:
            RuntimeError: If no active context is available
        """
        # Priority: override > active > fallback to error
        if self._override_context and self._override_context.validate():
            return self._override_context.runtime_db_path

        if self._active_context and self._active_context.validate():
            return self._active_context.runtime_db_path

        raise RuntimeError("No valid active repository context available")

    def get_repo_root(self) -> str:
        """Get the current repository root path.

        Returns:
            Root path of the current repository

        Raises:
            RuntimeError: If no active context is available
        """
        if self._override_context and self._override_context.validate():
            return self._override_context.repo_root

        if self._active_context and self._active_context.validate():
            return self._active_context.repo_root

        raise RuntimeError("No valid active repository context available")

    def get_context(self) -> RepoContext:
        """Get the current active context.

        Returns:
            Current repository context

        Raises:
            RuntimeError: If no active context is available
        """
        if self._override_context and self._override_context.validate():
            return self._override_context

        if self._active_context and self._active_context.validate():
            return self._active_context

        raise RuntimeError("No valid active repository context available")

    def is_context_active(self) -> bool:
        """Check if any context is currently active."""
        return (
            (self._override_context and self._override_context.validate()) or
            (self._active_context and self._active_context.validate())
        )

    def get_fallback_context(self, vault_path: str | Path) -> RepoContext:
        """Get context from vault path (for compatibility only)."""
        return RepoContext.from_vault_path(vault_path)

    def set_from_vault_fallback(self, vault_path: str | Path) -> None:
        """Set context from vault path (legacy compatibility)."""
        if self._context_lock:
            raise RuntimeError("Context is locked and cannot be modified")

        context = self.get_fallback_context(vault_path)
        context.source = "vault_fallback"
        self.set_active_context(context)


# Global instance for application-wide use
_selector_instance: Optional[RuntimeDBSelector] = None


def get_selector() -> RuntimeDBSelector:
    """Get the global runtime database selector instance."""
    global _selector_instance
    if _selector_instance is None:
        _selector_instance = RuntimeDBSelector()
    return _selector_instance


def reset_selector() -> None:
    """Reset the global selector (mainly for testing)."""
    global _selector_instance
    _selector_instance = None