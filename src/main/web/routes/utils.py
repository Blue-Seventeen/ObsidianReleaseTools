from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Mapping

from flask import Request, current_app, jsonify, request

from src.main.services import get_app_services


def serialize(value: Any) -> Any:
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
    payload = {"ok": True, "data": serialize(data)}
    payload.update({key: serialize(value) for key, value in extra.items()})
    return jsonify(payload), status_code


def api_error(message: str, *, status_code: int = 400, code: str | None = None, details: Any = None):
    payload = {
        "ok": False,
        "error": {
            "message": str(message),
            "code": code or "error",
            "details": serialize(details) if details is not None else None,
        },
    }
    return jsonify(payload), status_code


def get_services():
    return get_app_services(current_app)


def get_json_payload(req: Request | None = None) -> dict[str, Any]:
    target = req or request
    payload = target.get_json(silent=True)
    if payload is None:
        return {}
    if not isinstance(payload, Mapping):
        raise ValueError("JSON body must be an object.")
    return dict(payload)
