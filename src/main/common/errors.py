"""Shared exception types for platform-side services."""

from __future__ import annotations

from typing import Any


class PlatformError(Exception):
    """Base error carrying a stable machine-readable code."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Return a plain payload safe for APIs and logs."""

        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(PlatformError):
    """Raised when user input or payload shape is invalid."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("validation_error", message, details)


class ConfigurationError(PlatformError):
    """Raised when platform configuration is missing or inconsistent."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("configuration_error", message, details)


class PluginLoadError(PlatformError):
    """Raised when a plugin cannot be discovered, imported, or validated."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("plugin_load_error", message, details)


class NotFoundError(PlatformError):
    """Raised when a requested record or resource does not exist."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("not_found", message, details)


class ConflictError(PlatformError):
    """Raised when the current state conflicts with the requested operation."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("conflict", message, details)
