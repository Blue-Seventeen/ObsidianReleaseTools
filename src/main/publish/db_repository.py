"""Persistent repository for publish tasks and records using SQLite.

This module provides the persistent implementation of PublishRepository that stores
all publish-related data in the repository-level runtime.db, replacing the in-memory
implementation.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.main.infra.db import SQLiteDatabase
from src.main.publish.repository import (
    PublishRecord,
    PublishRepository,
    PublishTaskNotFoundError,
    PublishTaskRecord,
)
from src.main.publish.tasks import (
    STATUS_PENDING,
    build_history_entry,
    ensure_transition,
    normalize_task_status,
    utcnow_iso,
)
from src.main.repo_context.selector import get_selector


def _new_id(prefix: str) -> str:
    """Generate a unique ID."""
    import uuid
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _json_dumps(value: Any) -> str:
    """Safely serialize to JSON."""
    if value is None:
        return "{}"
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _json_loads(value: str | None) -> Any:
    """Safely deserialize from JSON."""
    if not value or value.strip() == "{}":
        return {}
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return {}


class PublishDBRepository(PublishRepository):
    """Persistent SQLite-based repository for publish tasks and records.

    This repository stores all publish-related data in the repository-level
    runtime.db, ensuring data persistence across process restarts.

    It consumes the shared repo context selector to determine which
    repository's runtime.db to use.
    """

    def __init__(self, runtime_db_path: str | Path | None = None) -> None:
        """Initialize the persistent repository.

        Args:
            runtime_db_path: Optional explicit path to runtime.db. If not provided,
                           will use the shared repo context selector to get the path.
        """
        if runtime_db_path is None:
            selector = get_selector()
            runtime_db_path = selector.get_runtime_db_path()

        self._db_path = Path(runtime_db_path)
        self._db = SQLiteDatabase(self._db_path)
        # Note: Schema is already initialized by initialize_runtime_db()
        # Do not re-initialize to avoid conflicts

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
        """Create a new publish task in the database."""
        actual_task_id = str(task_id or _new_id("publish"))
        now = utcnow_iso()

        # Create history entry
        history = [
            build_history_entry(
                STATUS_PENDING,
                "task_created",
                {
                    "plugin_id": str(plugin_id or "").strip(),
                    "account_id": str(account_id or "").strip(),
                    "article_id": str(article_id or "").strip(),
                },
            )
        ]

        # Insert task
        self._db.execute(
            """INSERT INTO publish_tasks (
                task_id, plugin_id, account_id, article_id, status, publish_mode,
                request_payload_json, account_context_json, login_payload_json,
                meta_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actual_task_id,
                str(plugin_id or "").strip(),
                str(account_id or "").strip(),
                str(article_id or "").strip(),
                STATUS_PENDING,
                str(publish_mode or "auto").strip().lower() or "auto",
                _json_dumps(request_payload or {}),
                _json_dumps(account_context or {}),
                _json_dumps(login_payload or {}),
                _json_dumps(metadata or {}),
                now,
                now,
            ),
        )

        # Insert history log
        self._db.execute(
            """INSERT INTO publish_task_logs (log_id, task_id, status, event, details_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (_new_id("log"), actual_task_id, STATUS_PENDING, "task_created", _json_dumps(history[0]["details"]), now),
        )

        return self.get_task(actual_task_id)  # type: ignore

    def get_task(self, task_id: str) -> PublishTaskRecord | None:
        """Get a task by ID."""
        row = self._db.fetch_one(
            "SELECT * FROM publish_tasks WHERE task_id = ?",
            (task_id,),
        )
        if row is None:
            return None
        return self._row_to_task(row)

    def list_tasks(self) -> list[PublishTaskRecord]:
        """List all tasks ordered by updated_at."""
        rows = self._db.fetch_all(
            "SELECT * FROM publish_tasks ORDER BY updated_at DESC",
        )
        return [self._row_to_task(row) for row in rows]

    def require_task(self, task_id: str) -> PublishTaskRecord:
        """Get a task or raise error."""
        task = self.get_task(task_id)
        if task is None:
            raise PublishTaskNotFoundError(f"Publish task {task_id!r} was not found.")
        return task

    def save_task(self, task: PublishTaskRecord) -> PublishTaskRecord:
        """Save an existing task."""
        return self.update_task(
            task.task_id,
            status=task.status,
            challenge_type=task.challenge_type,
            error_message=task.error_message,
            plugin_task_id=task.plugin_task_id,
            request_payload=task.request_payload,
            account_context=task.account_context,
            login_payload=task.login_payload,
            validated_payload=task.validated_payload,
            transformed_content=task.transformed_content,
            result=task.result,
            raw_response=task.raw_response,
            metadata=task.metadata,
        )

    def update_task(
        self,
        task_id: str,
        *,
        status: str | None = None,
        history_event: str | None = None,
        history_details: dict[str, Any] | None = None,
        **changes: Any,
    ) -> PublishTaskRecord:
        """Update a task with new values."""
        current = self.require_task(task_id)

        # Validate status transition
        next_status = current.status
        if status is not None:
            next_status = normalize_task_status(status, default=current.status)
            ensure_transition(current.status, next_status)

        # Build update SQL
        update_fields = []
        update_values = []

        if status is not None:
            update_fields.append("status = ?")
            update_values.append(next_status)

        for key, value in changes.items():
            db_field = self._task_field_to_db(key)
            if db_field:
                update_fields.append(f"{db_field} = ?")
                if key.endswith(("_payload", "_content", "_json", "result", "response", "metadata")):
                    update_values.append(_json_dumps(value))
                elif key == "challenge":
                    # Store challenge in meta_json
                    meta = dict(current.metadata or {})
                    meta["challenge"] = value
                    update_fields.append("meta_json = ?")
                    update_values.append(_json_dumps(meta))
                else:
                    update_values.append(str(value) if value is not None else None)

        update_fields.append("updated_at = ?")
        update_values.append(utcnow_iso())
        update_values.append(task_id)

        if update_fields:
            sql = f"UPDATE publish_tasks SET {', '.join(update_fields)} WHERE task_id = ?"
            self._db.execute(sql, update_values)

        # Add history log if status changed or event provided
        if status is not None or history_event is not None:
            self._db.execute(
                """INSERT INTO publish_task_logs (log_id, task_id, status, event, details_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    _new_id("log"),
                    task_id,
                    next_status,
                    history_event or "task_updated",
                    _json_dumps(history_details or {}),
                    utcnow_iso(),
                ),
            )

        # If there's a challenge, create/update challenge record
        if "challenge" in changes and changes["challenge"]:
            challenge = changes["challenge"]
            challenge_type = challenge.get("type", "manual_confirm")
            self._db.execute(
                """INSERT OR REPLACE INTO publish_task_challenges
                   (challenge_id, task_id, challenge_type, challenge_payload_json, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (_new_id("challenge"), task_id, challenge_type, _json_dumps(challenge), utcnow_iso()),
            )

        return self.get_task(task_id)  # type: ignore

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
        """Create a publish record."""
        now = utcnow_iso()
        record_id = _new_id("pubrec")

        self._db.execute(
            """INSERT INTO publish_records (
                record_id, task_id, plugin_id, account_id, article_id, status, source,
                publish_method, draft_id, platform_article_id, challenge_type, error_message,
                result_json, raw_response_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                record_id,
                task_id,
                str(plugin_id or "").strip(),
                str(account_id or "").strip(),
                str(article_id or "").strip(),
                normalize_task_status(status),
                str(source or "publish").strip() or "publish",
                str(publish_method or "").strip() or None,
                str(draft_id or "").strip() or None,
                str(platform_article_id or "").strip() or None,
                str(challenge_type or "").strip() or None,
                str(error_message or "").strip() or None,
                _json_dumps(result or {}),
                _json_dumps(raw_response or {}),
                now,
                now,
            ),
        )

        # Store address if available
        if platform_article_id:
            self._db.execute(
                """INSERT INTO publish_record_addresses
                   (address_id, record_id, address_type, address_value, platform, meta_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (_new_id("addr"), record_id, "platform_article_id", platform_article_id, plugin_id, "{}", now),
            )

        return self.get_record(record_id)  # type: ignore

    def get_record(self, record_id: str) -> PublishRecord | None:
        """Get a record by ID."""
        row = self._db.fetch_one(
            "SELECT * FROM publish_records WHERE record_id = ?",
            (record_id,),
        )
        if row is None:
            return None
        return self._row_to_record(row)

    def list_records(self, *, task_id: str | None = None) -> list[PublishRecord]:
        """List records, optionally filtered by task_id."""
        if task_id is None:
            rows = self._db.fetch_all("SELECT * FROM publish_records ORDER BY created_at DESC")
        else:
            rows = self._db.fetch_all(
                "SELECT * FROM publish_records WHERE task_id = ? ORDER BY created_at",
                (task_id,),
            )
        return [self._row_to_record(row) for row in rows]

    def latest_record(self, task_id: str) -> PublishRecord | None:
        """Get the latest record for a task."""
        rows = self._db.fetch_all(
            "SELECT * FROM publish_records WHERE task_id = ? ORDER BY created_at DESC LIMIT 1",
            (task_id,),
        )
        if not rows:
            return None
        return self._row_to_record(rows[0])

    def get_task_history(self, task_id: str) -> list[dict[str, Any]]:
        """Get history entries for a task."""
        rows = self._db.fetch_all(
            "SELECT * FROM publish_task_logs WHERE task_id = ? ORDER BY created_at ASC",
            (task_id,),
        )
        return [
            {
                "log_id": row["log_id"],
                "status": row["status"],
                "event": row["event"],
                "details": _json_loads(row["details_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def get_task_challenges(self, task_id: str) -> list[dict[str, Any]]:
        """Get challenges for a task."""
        rows = self._db.fetch_all(
            "SELECT * FROM publish_task_challenges WHERE task_id = ? ORDER BY created_at ASC",
            (task_id,),
        )
        return [
            {
                "challenge_id": row["challenge_id"],
                "challenge_type": row["challenge_type"],
                "payload": _json_loads(row["challenge_payload_json"]),
                "resolved_at": row["resolved_at"],
                "resolution_payload": _json_loads(row["resolution_payload_json"]) if row["resolution_payload_json"] else None,
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def get_record_addresses(self, record_id: str) -> list[dict[str, Any]]:
        """Get addresses for a record."""
        rows = self._db.fetch_all(
            "SELECT * FROM publish_record_addresses WHERE record_id = ? ORDER BY created_at ASC",
            (record_id,),
        )
        return [
            {
                "address_id": row["address_id"],
                "address_type": row["address_type"],
                "address_value": row["address_value"],
                "platform": row["platform"],
                "meta": _json_loads(row["meta_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def _row_to_task(self, row: dict[str, Any]) -> PublishTaskRecord:
        """Convert database row to PublishTaskRecord."""
        # Load history
        history = self.get_task_history(row["task_id"])

        # Load challenges
        challenges = self.get_task_challenges(row["task_id"])
        latest_challenge = challenges[-1] if challenges else None

        meta = _json_loads(row["meta_json"])
        challenge = meta.get("challenge") if isinstance(meta, dict) else None

        return PublishTaskRecord(
            task_id=row["task_id"],
            plugin_id=row["plugin_id"],
            account_id=row["account_id"],
            article_id=row["article_id"],
            status=row["status"],
            publish_mode=row["publish_mode"],
            challenge_type=row["challenge_type"],
            challenge=challenge,
            error_message=row["error_message"],
            plugin_task_id=row["plugin_task_id"],
            request_payload=_json_loads(row["request_payload_json"]),
            account_context=_json_loads(row["account_context_json"]),
            login_payload=_json_loads(row["login_payload_json"]),
            validated_payload=_json_loads(row["validated_payload_json"]),
            transformed_content=_json_loads(row["transformed_content_json"]),
            result=_json_loads(row["result_json"]),
            raw_response=_json_loads(row["raw_response_json"]),
            metadata=meta,
            history=history,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_record(self, row: dict[str, Any]) -> PublishRecord:
        """Convert database row to PublishRecord."""
        return PublishRecord(
            record_id=row["record_id"],
            task_id=row["task_id"],
            plugin_id=row["plugin_id"],
            account_id=row["account_id"],
            article_id=row["article_id"],
            status=row["status"],
            source=row["source"],
            publish_method=row["publish_method"],
            draft_id=row["draft_id"],
            platform_article_id=row["platform_article_id"],
            challenge_type=row["challenge_type"],
            error_message=row["error_message"],
            result=_json_loads(row["result_json"]),
            raw_response=_json_loads(row["raw_response_json"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _task_field_to_db(self, field: str) -> str | None:
        """Map task field name to database column."""
        mapping = {
            "challenge_type": "challenge_type",
            "error_message": "error_message",
            "plugin_task_id": "plugin_task_id",
            "request_payload": "request_payload_json",
            "account_context": "account_context_json",
            "login_payload": "login_payload_json",
            "validated_payload": "validated_payload_json",
            "transformed_content": "transformed_content_json",
            "result": "result_json",
            "raw_response": "raw_response_json",
            "metadata": "meta_json",
        }
        return mapping.get(field)


__all__ = ["PublishDBRepository"]
