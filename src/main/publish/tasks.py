from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping


STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
STATUS_WAITING_CHALLENGE = "waiting_challenge"
STATUS_SUCCESS = "success"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"

KNOWN_TASK_STATUSES = frozenset(
    {
        STATUS_PENDING,
        STATUS_RUNNING,
        STATUS_WAITING_CHALLENGE,
        STATUS_SUCCESS,
        STATUS_FAILED,
        STATUS_CANCELLED,
    }
)

TERMINAL_TASK_STATUSES = frozenset({STATUS_SUCCESS, STATUS_FAILED, STATUS_CANCELLED})

_ALLOWED_TRANSITIONS = {
    STATUS_PENDING: frozenset(
        {
            STATUS_PENDING,
            STATUS_RUNNING,
            STATUS_WAITING_CHALLENGE,
            STATUS_SUCCESS,
            STATUS_FAILED,
            STATUS_CANCELLED,
        }
    ),
    STATUS_RUNNING: frozenset(
        {
            STATUS_PENDING,
            STATUS_RUNNING,
            STATUS_WAITING_CHALLENGE,
            STATUS_SUCCESS,
            STATUS_FAILED,
            STATUS_CANCELLED,
        }
    ),
    STATUS_WAITING_CHALLENGE: frozenset(
        {
            STATUS_PENDING,
            STATUS_RUNNING,
            STATUS_WAITING_CHALLENGE,
            STATUS_SUCCESS,
            STATUS_FAILED,
            STATUS_CANCELLED,
        }
    ),
    STATUS_SUCCESS: frozenset({STATUS_SUCCESS}),
    STATUS_FAILED: frozenset({STATUS_FAILED}),
    STATUS_CANCELLED: frozenset({STATUS_CANCELLED}),
}


class PublishTaskTransitionError(ValueError):
    """Raised when a publish task tries to move to an invalid status."""


def utcnow_iso() -> str:
    """Return a stable ISO-8601 timestamp in UTC."""

    return datetime.now(timezone.utc).isoformat()


def normalize_task_status(status: str | None, default: str = STATUS_PENDING) -> str:
    """Normalize task status values to the shared contract."""

    normalized = str(status or "").strip().lower()
    if not normalized:
        return default
    if normalized not in KNOWN_TASK_STATUSES:
        return default
    return normalized


def can_transition_task_status(current: str, target: str) -> bool:
    """Check whether a task may move to the target state."""

    normalized_current = normalize_task_status(current)
    normalized_target = normalize_task_status(target, default="")
    return normalized_target in _ALLOWED_TRANSITIONS.get(normalized_current, frozenset())


def ensure_transition(current: str, target: str) -> None:
    """Validate a task transition or raise a descriptive error."""

    if not can_transition_task_status(current, target):
        raise PublishTaskTransitionError(
            f"Cannot transition publish task from {normalize_task_status(current)!r} "
            f"to {normalize_task_status(target)!r}."
        )


def build_history_entry(status: str, event: str, details: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Create a serializable task-history entry."""

    return {
        "at": utcnow_iso(),
        "status": normalize_task_status(status),
        "event": str(event or "task_updated").strip() or "task_updated",
        "details": dict(details or {}),
    }


def derive_task_status(response: Mapping[str, Any], *, challenge_present: bool = False) -> str:
    """Infer a platform task status from a normalized plugin response."""

    if challenge_present:
        return STATUS_WAITING_CHALLENGE

    task_section = response.get("task")
    if isinstance(task_section, Mapping):
        candidate = normalize_task_status(str(task_section.get("status") or ""), default="")
        if candidate:
            return candidate

    result_section = response.get("result")
    if isinstance(result_section, Mapping):
        candidate = normalize_task_status(str(result_section.get("status") or ""), default="")
        if candidate:
            return candidate

    if response.get("ok", True):
        return STATUS_SUCCESS
    return STATUS_FAILED


__all__ = [
    "KNOWN_TASK_STATUSES",
    "PublishTaskTransitionError",
    "STATUS_CANCELLED",
    "STATUS_FAILED",
    "STATUS_PENDING",
    "STATUS_RUNNING",
    "STATUS_SUCCESS",
    "STATUS_WAITING_CHALLENGE",
    "TERMINAL_TASK_STATUSES",
    "build_history_entry",
    "can_transition_task_status",
    "derive_task_status",
    "ensure_transition",
    "normalize_task_status",
    "utcnow_iso",
]
