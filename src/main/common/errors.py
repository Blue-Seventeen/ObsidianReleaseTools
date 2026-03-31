"""Shared exception types for platform-side services."""

from __future__ import annotations

from typing import Any


class PlatformError(Exception):
    """Base error carrying a stable machine-readable code."""

    def __init__(
        self,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
        *,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}
        self.cause = cause

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"

    def to_dict(self) -> dict[str, Any]:
        """Return a plain payload safe for APIs and logs."""

        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


def error_details(**details: Any) -> dict[str, Any]:
    return {key: value for key, value in details.items() if value is not None}


def coerce_error(
    error: PlatformError | Exception,
    *,
    code: str = "unexpected_error",
    details: dict[str, Any] | None = None,
    message: str | None = None,
) -> PlatformError:
    if isinstance(error, PlatformError):
        if message is None and not details:
            return error
        merged_details = dict(error.details)
        if details:
            merged_details.update(details)
        return PlatformError(error.code, message or error.message, merged_details, cause=error.cause)

    merged_details = error_details(
        cause_type=type(error).__name__,
        cause_message=str(error) or None,
    )
    if details:
        merged_details.update(details)
    return UnexpectedError(message or str(error) or "Unexpected platform error.", merged_details, cause=error)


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


class UnexpectedError(PlatformError):
    """Raised when an unclassified exception must cross a module boundary."""

    def __init__(
        self,
        message: str = "Unexpected platform error.",
        details: dict[str, Any] | None = None,
        *,
        cause: Exception | None = None,
    ) -> None:
        super().__init__("unexpected_error", message, details, cause=cause)
