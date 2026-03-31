from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Mapping

from flask import Request, current_app, jsonify, request

from src.main.services import get_app_services


def serialize(value: Any) -> Any:
    """Serialize complex types to JSON-compatible primitives.

    Handles:
        - datetime -> ISO format string
        - Enum -> value
        - Path -> string
        - dataclass -> dict
        - Objects with to_dict() method -> dict
        - Recursive dict, list, tuple, set processing

    Args:
        value: Any Python object to serialize

    Returns:
        JSON-serializable representation of the value
    """
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return serialize(asdict(value))
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return serialize(value.to_dict())
    if isinstance(value, dict):
        return {str(key): serialize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [serialize(item) for item in value]
    return value


def api_success(data: Any = None, *, status_code: int = 200, **extra: Any):
    """Create a standardized API success response.

    Args:
        data: Response payload
        status_code: HTTP status code (default: 200)
        **extra: Additional top-level fields

    Returns:
        Tuple of (JSON response, status_code)

    Response Format:
        {
            "ok": true,
            "data": <serialized data>,
            ...extra
        }
    """
    payload = {"ok": True, "data": serialize(data)}
    payload.update({key: serialize(value) for key, value in extra.items()})
    return jsonify(payload), status_code


def api_error(message: str, *, status_code: int = 400, code: str | None = None, details: Any = None):
    """Create a standardized API error response.

    Args:
        message: Human-readable error message
        status_code: HTTP status code (default: 400)
        code: Machine-readable error code (default: "error")
        details: Additional error context (optional)

    Returns:
        Tuple of (JSON response, status_code)

    Response Format:
        {
            "ok": false,
            "error": {
                "message": "<error message>",
                "code": "<error code>",
                "details": <additional context>
            }
        }
    """
    payload = {
        "ok": False,
        "error": {
            "message": str(message),
            "code": code or "error",
            "details": serialize(details) if details is not None else None,
        },
    }
    return jsonify(payload), status_code


def handle_route_errors(
    *,
    default_error_code: str = "route_error",
    default_status_code: int = 500,
    exception_map: dict[type[Exception], tuple[str, int]] | None = None,
):
    """Decorator for standardized route error handling.

    Catches exceptions and converts them to api_error responses with
    appropriate error codes and status codes.

    Args:
        default_error_code: Default error code for unhandled exceptions
        default_status_code: Default HTTP status for unhandled exceptions
        exception_map: Mapping of exception types to (error_code, status_code)

    Example:
        @handle_route_errors(
            default_error_code="analytics_error",
            exception_map={
                ValueError: ("invalid_input", 400),
                RuntimeError: ("context_error", 500),
            },
        )
        def my_route():
            ...
    """
    exception_map = exception_map or {}

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # Check exception type mapping
                for exc_type, (code, status) in exception_map.items():
                    if isinstance(e, exc_type):
                        return api_error(str(e), status_code=status, code=code)
                # Use default
                return api_error(
                    str(e),
                    status_code=default_status_code,
                    code=default_error_code,
                )

        return wrapper

    return decorator


def get_services():
    """Get the platform services from the Flask app context.

    Returns:
        AppServices instance containing all platform services

    Raises:
        RuntimeError: If services are not available in app context
    """
    return get_app_services(current_app)


def get_json_payload(req: Request | None = None) -> dict[str, Any]:
    """Extract and validate JSON request payload.

    Args:
        req: Flask request object (uses current request if None)

    Returns:
        Parsed JSON payload as dict

    Raises:
        ValueError: If JSON body is missing or not an object
    """
    target = req or request
    payload = target.get_json(silent=True)
    if payload is None:
        return {}
    if not isinstance(payload, Mapping):
        raise ValueError("JSON body must be an object.")
    return dict(payload)
