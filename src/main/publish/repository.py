from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field, replace
from threading import RLock
from typing import Any
from uuid import uuid4

from src.main.publish.tasks import (
    STATUS_PENDING,
    build_history_entry,
    ensure_transition,
    normalize_task_status,
    utcnow_iso,
)


class PublishTaskNotFoundError(KeyError):
    """Raised when a publish task does not exist in the repository."""


def _clone(value: Any) -> Any:
    return deepcopy(value)


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


@dataclass(frozen=True)
class PublishTaskRecord:
    """In-memory publish-task snapshot."""

    task_id: str
    plugin_id: str
    account_id: str
    article_id: str
    platform_id: str = ""
    repo_id: str = ""
    status: str = STATUS_PENDING
    trigger_source: str = "manual"
    task_type: str = "publish"
    publish_mode: str = "auto"
    progress_percent: int = 0
    current_step_code: str | None = None
    current_step_text: str | None = None
    priority_code: str = "normal"
    queue_position: int | None = None
    retry_count: int = 0
    max_retry_count: int = 0
    challenge_type: str | None = None
    challenge: dict[str, Any] | None = None
    error_message: str | None = None
    plugin_task_id: str | None = None
    request_payload: dict[str, Any] = field(default_factory=dict)
    account_context: dict[str, Any] = field(default_factory=dict)
    login_payload: dict[str, Any] = field(default_factory=dict)
    validated_payload: dict[str, Any] = field(default_factory=dict)
    transformed_content: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] = field(default_factory=dict)
    raw_response: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)
    started_at: str | None = None
    finished_at: str | None = None
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["status"] = normalize_task_status(self.status)
        return payload


@dataclass(frozen=True)
class PublishRecord:
    """Persisted execution result for a publish attempt."""

    record_id: str
    task_id: str
    plugin_id: str
    account_id: str
    article_id: str
    status: str
    source: str
    repo_id: str = ""
    platform_id: str = ""
    publish_method: str | None = None
    draft_id: str | None = None
    platform_article_id: str | None = None
    title_snapshot: str = ""
    content_md5: str = ""
    published_at: str | None = None
    last_synced_at: str | None = None
    challenge_type: str | None = None
    error_message: str | None = None
    result: dict[str, Any] = field(default_factory=dict)
    raw_response: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["status"] = normalize_task_status(self.status)
        return payload


class PublishRepository:
    """Simple thread-safe in-memory repository for WS05 flows."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._tasks: dict[str, PublishTaskRecord] = {}
        self._records: dict[str, PublishRecord] = {}
        self._task_records: dict[str, list[str]] = {}

    def create_task(
        self,
        *,
        plugin_id: str,
        account_id: str,
        article_id: str,
        publish_mode: str = "auto",
        request_payload: dict[str, Any] | None = None,
        account_context: dict[str, Any] | None = None,
        login_payload: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        task_id: str | None = None,
    ) -> PublishTaskRecord:
        with self._lock:
            actual_task_id = str(task_id or _new_id("publish"))
            now = utcnow_iso()
            task = PublishTaskRecord(
                task_id=actual_task_id,
                plugin_id=str(plugin_id or "").strip(),
                platform_id=str(plugin_id or "").strip(),
                account_id=str(account_id or "").strip(),
                article_id=str(article_id or "").strip(),
                publish_mode=str(publish_mode or "auto").strip().lower() or "auto",
                request_payload=_clone(request_payload or {}),
                account_context=_clone(account_context or {}),
                login_payload=_clone(login_payload or {}),
                metadata=_clone(metadata or {}),
                history=[
                    build_history_entry(
                        STATUS_PENDING,
                        "task_created",
                        {
                            "plugin_id": str(plugin_id or "").strip(),
                            "account_id": str(account_id or "").strip(),
                            "article_id": str(article_id or "").strip(),
                        },
                    )
                ],
                created_at=now,
                updated_at=now,
            )
            self._tasks[actual_task_id] = task
            self._task_records.setdefault(actual_task_id, [])
            return task

    def get_task(self, task_id: str) -> PublishTaskRecord | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None
            return _clone(task)

    def list_tasks(self) -> list[PublishTaskRecord]:
        with self._lock:
            tasks = sorted(
                self._tasks.values(),
                key=lambda item: (item.updated_at, item.task_id),
                reverse=True,
            )
            return [_clone(task) for task in tasks]

    def require_task(self, task_id: str) -> PublishTaskRecord:
        task = self.get_task(task_id)
        if task is None:
            raise PublishTaskNotFoundError(f"Publish task {task_id!r} was not found.")
        return task

    def save_task(self, task: PublishTaskRecord) -> PublishTaskRecord:
        with self._lock:
            self._tasks[task.task_id] = _clone(task)
            self._task_records.setdefault(task.task_id, [])
            return _clone(task)

    def update_task(
        self,
        task_id: str,
        *,
        status: str | None = None,
        history_event: str | None = None,
        history_details: dict[str, Any] | None = None,
        **changes: Any,
    ) -> PublishTaskRecord:
        with self._lock:
            current = self._tasks.get(task_id)
            if current is None:
                raise PublishTaskNotFoundError(f"Publish task {task_id!r} was not found.")

            next_status = current.status
            if status is not None:
                next_status = normalize_task_status(status, default=current.status)
                ensure_transition(current.status, next_status)

            new_history = list(current.history)
            if status is not None or history_event is not None:
                new_history.append(
                    build_history_entry(
                        next_status,
                        history_event or "task_updated",
                        history_details or {},
                    )
                )

            updated = replace(
                current,
                status=next_status,
                history=new_history,
                updated_at=utcnow_iso(),
                **{key: _clone(value) for key, value in changes.items()},
            )
            self._tasks[task_id] = updated
            return _clone(updated)

    def create_record(
        self,
        *,
        task_id: str,
        plugin_id: str,
        account_id: str,
        article_id: str,
        status: str,
        source: str,
        publish_method: str | None = None,
        draft_id: str | None = None,
        platform_article_id: str | None = None,
        challenge_type: str | None = None,
        error_message: str | None = None,
        result: dict[str, Any] | None = None,
        raw_response: dict[str, Any] | None = None,
    ) -> PublishRecord:
        with self._lock:
            now = utcnow_iso()
            record = PublishRecord(
                record_id=_new_id("pubrec"),
                task_id=task_id,
                plugin_id=str(plugin_id or "").strip(),
                platform_id=str(plugin_id or "").strip(),
                account_id=str(account_id or "").strip(),
                article_id=str(article_id or "").strip(),
                status=normalize_task_status(status),
                source=str(source or "publish").strip() or "publish",
                publish_method=str(publish_method or "").strip() or None,
                draft_id=str(draft_id or "").strip() or None,
                platform_article_id=str(platform_article_id or "").strip() or None,
                title_snapshot=str(article_id or "").strip(),
                content_md5=str(article_id or "").strip(),
                challenge_type=str(challenge_type or "").strip() or None,
                error_message=str(error_message or "").strip() or None,
                result=_clone(result or {}),
                raw_response=_clone(raw_response or {}),
                created_at=now,
                updated_at=now,
            )
            self._records[record.record_id] = record
            self._task_records.setdefault(task_id, []).append(record.record_id)
            return _clone(record)

    def list_records(self, *, task_id: str | None = None) -> list[PublishRecord]:
        with self._lock:
            if task_id is None:
                records = self._records.values()
                return [_clone(record) for record in records]

            record_ids = self._task_records.get(task_id, [])
            return [_clone(self._records[record_id]) for record_id in record_ids if record_id in self._records]

    def latest_record(self, task_id: str) -> PublishRecord | None:
        records = self.list_records(task_id=task_id)
        if not records:
            return None
        return records[-1]


__all__ = [
    "PublishRecord",
    "PublishRepository",
    "PublishTaskNotFoundError",
    "PublishTaskRecord",
]
