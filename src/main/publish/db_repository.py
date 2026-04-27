"""Persistent repository for publish tasks and records using runtime.db."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.main.infra.migration import initialize_runtime_db
from src.main.publish.repository import PublishRecord, PublishRepository, PublishTaskNotFoundError, PublishTaskRecord
from src.main.publish.tasks import STATUS_FAILED, STATUS_PENDING, STATUS_RUNNING, TERMINAL_TASK_STATUSES, ensure_transition, normalize_task_status, utcnow_iso
from src.main.repo_context.selector import get_selector


def _new_id(prefix: str) -> str:
    import uuid
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _json_dumps(value: Any) -> str:
    if value is None:
        return "{}"
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _json_loads(value: str | None) -> Any:
    if not value or value.strip() == "{}":
        return {}
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return {}


def _md5_text(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


class PublishDBRepository(PublishRepository):
    """SQLite-backed repository aligned with the current runtime schema."""

    def __init__(self, runtime_db_path: str | Path | None = None) -> None:
        if runtime_db_path is None:
            runtime_db_path = get_selector().get_runtime_db_path()
        self._db_path = Path(runtime_db_path)
        self._db = initialize_runtime_db(self._db_path)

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
        now = utcnow_iso()
        actual_task_id = str(task_id or _new_id("publish"))
        repo_id = self._resolve_repo_id()
        self._ensure_repo_profile(repo_id)
        request_payload = dict(request_payload or {})
        metadata = dict(metadata or {})
        envelope = {
            "plugin_id": str(plugin_id or "").strip(),
            "platform_id": str(metadata.get("platform_id") or request_payload.get("platform_id") or plugin_id or "").strip(),
            "account_id": str(account_id or "").strip(),
            "request_payload": request_payload,
            "account_context": dict(account_context or {}),
            "login_payload": dict(login_payload or {}),
            "validated_payload": {},
            "transformed_content": {},
            "result": {},
            "raw_response": {},
            "metadata": metadata,
            "plugin_task_id": None,
        }
        self._db.execute(
            """
            INSERT INTO publish_tasks (
                task_id, repo_id, article_id, trigger_source, task_type, publish_mode,
                status, progress_percent, current_step_code, current_step_text,
                priority_code, queue_position, retry_count, max_retry_count,
                challenge_type, request_payload_json, error_message, started_at,
                finished_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                actual_task_id,
                repo_id,
                str(article_id or "").strip() or None,
                str(metadata.get("trigger_source") or request_payload.get("trigger_source") or "manual"),
                str(metadata.get("task_type") or request_payload.get("task_type") or "publish"),
                str(publish_mode or "auto").strip().lower() or "auto",
                STATUS_PENDING,
                int(metadata.get("progress_percent") or 0),
                metadata.get("current_step_code"),
                metadata.get("current_step_text"),
                str(metadata.get("priority_code") or request_payload.get("priority_code") or "normal"),
                metadata.get("queue_position"),
                int(metadata.get("retry_count") or 0),
                int(metadata.get("max_retry_count") or 0),
                None,
                _json_dumps(envelope),
                None,
                None,
                None,
                now,
                now,
            ),
        )
        self._upsert_primary_target(actual_task_id, envelope["plugin_id"], envelope["platform_id"] or envelope["plugin_id"], envelope["account_id"], STATUS_PENDING, metadata.get("current_step_code"), None, None, None, {}, now, now)
        self._insert_log(actual_task_id, "info", "task_created", "任务已创建", {"plugin_id": envelope["plugin_id"], "account_id": envelope["account_id"], "article_id": article_id}, now)
        return self.get_task(actual_task_id)  # type: ignore[return-value]

    def get_task(self, task_id: str) -> PublishTaskRecord | None:
        row = self._db.fetch_one("SELECT * FROM publish_tasks WHERE task_id = ?", (task_id,))
        return None if row is None else self._row_to_task(row)

    def list_tasks(self) -> list[PublishTaskRecord]:
        return [self._row_to_task(row) for row in self._db.fetch_all("SELECT * FROM publish_tasks ORDER BY updated_at DESC, created_at DESC")]

    def require_task(self, task_id: str) -> PublishTaskRecord:
        task = self.get_task(task_id)
        if task is None:
            raise PublishTaskNotFoundError(f"Publish task {task_id!r} was not found.")
        return task

    def save_task(self, task: PublishTaskRecord) -> PublishTaskRecord:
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
            progress_percent=task.progress_percent,
            current_step_code=task.current_step_code,
            current_step_text=task.current_step_text,
            priority_code=task.priority_code,
            queue_position=task.queue_position,
            retry_count=task.retry_count,
            max_retry_count=task.max_retry_count,
            started_at=task.started_at,
            finished_at=task.finished_at,
        )

    def update_task(self, task_id: str, *, status: str | None = None, history_event: str | None = None, history_details: dict[str, Any] | None = None, **changes: Any) -> PublishTaskRecord:
        current = self.require_task(task_id)
        row = self._db.fetch_one("SELECT * FROM publish_tasks WHERE task_id = ?", (task_id,))
        if row is None:
            raise PublishTaskNotFoundError(f"Publish task {task_id!r} was not found.")
        next_status = current.status
        if status is not None:
            next_status = normalize_task_status(status, default=current.status)
            ensure_transition(current.status, next_status)

        envelope = self._read_task_envelope(row.get("request_payload_json"))
        for key in ("request_payload", "account_context", "login_payload", "validated_payload", "transformed_content", "result", "raw_response"):
            if key in changes:
                envelope[key] = changes.pop(key) or {}
        if "metadata" in changes:
            merged = dict(envelope.get("metadata") or {})
            merged.update(dict(changes.pop("metadata") or {}))
            envelope["metadata"] = merged
        if "plugin_task_id" in changes:
            envelope["plugin_task_id"] = changes.pop("plugin_task_id")
        challenge = changes.pop("challenge", envelope.get("challenge"))
        envelope["challenge"] = challenge

        update_fields: list[str] = []
        update_values: list[Any] = []
        if status is not None:
            update_fields.append("status = ?")
            update_values.append(next_status)
        mapping = {
            "challenge_type": "challenge_type",
            "error_message": "error_message",
            "progress_percent": "progress_percent",
            "current_step_code": "current_step_code",
            "current_step_text": "current_step_text",
            "priority_code": "priority_code",
            "queue_position": "queue_position",
            "retry_count": "retry_count",
            "max_retry_count": "max_retry_count",
            "started_at": "started_at",
            "finished_at": "finished_at",
            "publish_mode": "publish_mode",
            "trigger_source": "trigger_source",
            "task_type": "task_type",
        }
        for field, column in mapping.items():
            if field in changes:
                update_fields.append(f"{column} = ?")
                update_values.append(changes.pop(field))
        now = utcnow_iso()
        if next_status == STATUS_RUNNING and not (row.get("started_at") or changes.get("started_at")):
            update_fields.append("started_at = ?")
            update_values.append(now)
        if next_status in TERMINAL_TASK_STATUSES and not (row.get("finished_at") or changes.get("finished_at")):
            update_fields.append("finished_at = ?")
            update_values.append(now)
        update_fields.append("request_payload_json = ?")
        update_values.append(_json_dumps(envelope))
        update_fields.append("updated_at = ?")
        update_values.append(now)
        update_values.append(task_id)
        self._db.execute(f"UPDATE publish_tasks SET {', '.join(update_fields)} WHERE task_id = ?", update_values)

        refreshed = self.get_task(task_id)
        if refreshed is None:
            raise PublishTaskNotFoundError(f"Publish task {task_id!r} was not found after update.")
        self._upsert_primary_target(task_id, refreshed.plugin_id, refreshed.platform_id or refreshed.plugin_id, refreshed.account_id, next_status, refreshed.current_step_code, refreshed.error_message, refreshed.started_at, refreshed.finished_at, envelope.get("result") or {}, refreshed.created_at, refreshed.updated_at)
        if status is not None or history_event is not None:
            self._insert_log(task_id, "error" if next_status == STATUS_FAILED else "info", history_event or "task_updated", self._default_log_message(next_status, history_event), history_details or {}, now)
        if challenge:
            payload = dict(challenge)
            self._db.execute(
                """
                INSERT OR REPLACE INTO publish_task_challenges (
                    challenge_id, task_id, target_id, challenge_type, status, qr_code_url,
                    expires_at, payload_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(payload.get("challenge_id") or _new_id("challenge")),
                    task_id,
                    self._primary_target_id(task_id),
                    str(payload.get("type") or refreshed.challenge_type or "manual_confirm"),
                    str(payload.get("status") or "pending"),
                    payload.get("qr_code_url") or payload.get("qrCodeUrl"),
                    payload.get("expires_at") or payload.get("expiresAt"),
                    _json_dumps(payload),
                    now,
                    now,
                ),
            )
        return refreshed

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
        now = utcnow_iso()
        record_id = _new_id("pubrec")
        task = self.get_task(task_id)
        repo_id = task.repo_id if task else self._resolve_repo_id()
        self._ensure_repo_profile(repo_id)
        article_row = self._db.fetch_one("SELECT title, content_md5 FROM articles WHERE article_id = ?", (article_id,)) or {}
        title_snapshot = str(article_row.get("title") or article_id or "Untitled")
        content_md5 = str(article_row.get("content_md5") or _md5_text(article_id or record_id))
        payload = {
            "source": source,
            "publish_method": publish_method,
            "challenge_type": challenge_type,
            "error_message": error_message,
            "result": result or {},
            "raw_response": raw_response or {},
        }
        self._db.execute(
            """
            INSERT INTO publish_records (
                record_id, repo_id, article_id, plugin_id, platform_id, account_id,
                task_id, publish_profile_id, version_no, status, draft_id, platform_article_id,
                title_snapshot, content_md5, published_at, last_synced_at, result_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                repo_id,
                str(article_id or "").strip(),
                str(plugin_id or "").strip(),
                (task.platform_id if task else "") or str(plugin_id or "").strip(),
                str(account_id or "").strip() or None,
                task_id,
                None,
                1,
                normalize_task_status(status),
                str(draft_id or "").strip() or None,
                str(platform_article_id or "").strip() or None,
                title_snapshot,
                content_md5,
                now if normalize_task_status(status) in TERMINAL_TASK_STATUSES else None,
                now,
                _json_dumps(payload),
                now,
                now,
            ),
        )
        if platform_article_id:
            self._db.execute(
                "INSERT INTO publish_record_addresses (record_id, address_type, address_value, is_primary, created_at) VALUES (?, ?, ?, ?, ?)",
                (record_id, "platform_article_id", platform_article_id, 1, now),
            )
        address_sources = dict(result or {})
        nested_result = address_sources.get("result")
        if isinstance(nested_result, dict):
            address_sources.update(nested_result)
        for address_type, raw_value in (
            ("draft_id", draft_id),
            ("draft_media_id", address_sources.get("draft_media_id")),
            ("backend_edit_url", address_sources.get("backend_edit_url")),
            ("backend_app_id", address_sources.get("backend_app_id")),
            ("backend_file_id", address_sources.get("backend_file_id")),
        ):
            value = str(raw_value or "").strip()
            if not value:
                continue
            self._db.execute(
                "INSERT INTO publish_record_addresses (record_id, address_type, address_value, is_primary, created_at) VALUES (?, ?, ?, ?, ?)",
                (record_id, address_type, value, 1 if address_type == "backend_edit_url" and not platform_article_id else 0, now),
            )
        return self.get_record(record_id)  # type: ignore[return-value]

    def get_record(self, record_id: str) -> PublishRecord | None:
        row = self._db.fetch_one("SELECT * FROM publish_records WHERE record_id = ?", (record_id,))
        return None if row is None else self._row_to_record(row)

    def list_records(self, *, task_id: str | None = None) -> list[PublishRecord]:
        if task_id is None:
            rows = self._db.fetch_all("SELECT * FROM publish_records ORDER BY created_at DESC")
        else:
            rows = self._db.fetch_all("SELECT * FROM publish_records WHERE task_id = ? ORDER BY created_at", (task_id,))
        return [self._row_to_record(row) for row in rows]

    def latest_record(self, task_id: str) -> PublishRecord | None:
        rows = self._db.fetch_all("SELECT * FROM publish_records WHERE task_id = ? ORDER BY created_at DESC LIMIT 1", (task_id,))
        return None if not rows else self._row_to_record(rows[0])

    def get_task_history(self, task_id: str) -> list[dict[str, Any]]:
        rows = self._db.fetch_all(
            "SELECT log_id, level, event_code, message, detail_json, occurred_at FROM publish_task_logs WHERE task_id = ? ORDER BY occurred_at ASC",
            (task_id,),
        )
        return [{"log_id": row["log_id"], "status": "", "event": row["event_code"], "message": row["message"], "level": row["level"], "details": _json_loads(row["detail_json"]), "created_at": row["occurred_at"]} for row in rows]

    def get_task_challenges(self, task_id: str) -> list[dict[str, Any]]:
        rows = self._db.fetch_all(
            "SELECT challenge_id, challenge_type, status, qr_code_url, expires_at, payload_json, created_at, updated_at FROM publish_task_challenges WHERE task_id = ? ORDER BY created_at ASC",
            (task_id,),
        )
        return [{"challenge_id": row["challenge_id"], "challenge_type": row["challenge_type"], "status": row["status"], "qr_code_url": row["qr_code_url"], "expires_at": row["expires_at"], "payload": _json_loads(row["payload_json"]), "resolved_at": None, "resolution_payload": None, "created_at": row["created_at"], "updated_at": row["updated_at"]} for row in rows]

    def get_record_addresses(self, record_id: str) -> list[dict[str, Any]]:
        rows = self._db.fetch_all("SELECT id, address_type, address_value, is_primary, created_at FROM publish_record_addresses WHERE record_id = ? ORDER BY created_at ASC, id ASC", (record_id,))
        return [{"address_id": row["id"], "address_type": row["address_type"], "address_value": row["address_value"], "platform": "", "meta": {"is_primary": bool(row["is_primary"])}, "created_at": row["created_at"]} for row in rows]

    def get_task_targets(self, task_id: str) -> list[dict[str, Any]]:
        return self._db.fetch_all("SELECT * FROM publish_task_targets WHERE task_id = ? ORDER BY created_at ASC, target_id ASC", (task_id,))

    def _row_to_task(self, row: dict[str, Any]) -> PublishTaskRecord:
        history = self.get_task_history(row["task_id"])
        challenges = self.get_task_challenges(row["task_id"])
        targets = self.get_task_targets(row["task_id"])
        latest_record = self.latest_record(row["task_id"])
        envelope = self._read_task_envelope(row.get("request_payload_json"))
        primary_target = targets[0] if targets else {}
        metadata = dict(envelope.get("metadata") or {})
        metadata.update({"targets": targets, "progress": row.get("progress_percent") or 0, "step": row.get("current_step_text"), "priority_code": row.get("priority_code"), "queue_position": row.get("queue_position"), "retry_count": row.get("retry_count") or 0, "max_retry_count": row.get("max_retry_count") or 0, "repo_id": row.get("repo_id"), "trigger_source": row.get("trigger_source"), "task_type": row.get("task_type"), "platform_id": primary_target.get("platform_id") or envelope.get("platform_id"), "latest_record": latest_record.to_dict() if latest_record else None})
        latest_challenge = challenges[-1] if challenges else None
        challenge = envelope.get("challenge")
        if not challenge and latest_challenge:
            challenge = dict(latest_challenge.get("payload") or {})
            challenge.setdefault("challenge_id", latest_challenge.get("challenge_id"))
            challenge.setdefault("type", latest_challenge.get("challenge_type"))
            if latest_challenge.get("qr_code_url"):
                challenge.setdefault("qr_code_url", latest_challenge.get("qr_code_url"))
            if latest_challenge.get("expires_at"):
                challenge.setdefault("expires_at", latest_challenge.get("expires_at"))
        result_payload = dict(envelope.get("result") or {})
        if latest_record and not result_payload:
            result_payload = dict(latest_record.result or {})
        plugin_id = str(primary_target.get("plugin_id") or envelope.get("plugin_id") or (envelope.get("request_payload") or {}).get("plugin_id") or "").strip()
        platform_id = str(primary_target.get("platform_id") or envelope.get("platform_id") or plugin_id or "").strip()
        account_id = str(primary_target.get("account_id") or envelope.get("account_id") or (envelope.get("request_payload") or {}).get("account_id") or "").strip()
        return PublishTaskRecord(task_id=row["task_id"], plugin_id=plugin_id, account_id=account_id, article_id=row.get("article_id") or "", platform_id=platform_id, repo_id=row.get("repo_id") or "", status=row["status"], trigger_source=row.get("trigger_source") or "manual", task_type=row.get("task_type") or "publish", publish_mode=row.get("publish_mode") or "auto", progress_percent=int(row.get("progress_percent") or 0), current_step_code=row.get("current_step_code"), current_step_text=row.get("current_step_text"), priority_code=row.get("priority_code") or "normal", queue_position=row.get("queue_position"), retry_count=int(row.get("retry_count") or 0), max_retry_count=int(row.get("max_retry_count") or 0), challenge_type=row.get("challenge_type"), challenge=challenge if isinstance(challenge, dict) else None, error_message=row.get("error_message"), plugin_task_id=envelope.get("plugin_task_id"), request_payload=dict(envelope.get("request_payload") or {}), account_context=dict(envelope.get("account_context") or {}), login_payload=dict(envelope.get("login_payload") or {}), validated_payload=dict(envelope.get("validated_payload") or {}), transformed_content=dict(envelope.get("transformed_content") or {}), result=result_payload, raw_response=dict(envelope.get("raw_response") or {}), metadata=metadata, history=history, started_at=row.get("started_at"), finished_at=row.get("finished_at"), created_at=row["created_at"], updated_at=row["updated_at"])

    def _row_to_record(self, row: dict[str, Any]) -> PublishRecord:
        payload = _json_loads(row.get("result_json"))
        return PublishRecord(record_id=row["record_id"], task_id=row.get("task_id") or "", plugin_id=row.get("plugin_id") or "", account_id=row.get("account_id") or "", article_id=row.get("article_id") or "", status=row["status"], source=str(payload.get("source") or "publish"), repo_id=row.get("repo_id") or "", platform_id=row.get("platform_id") or "", publish_method=payload.get("publish_method"), draft_id=row.get("draft_id"), platform_article_id=row.get("platform_article_id"), title_snapshot=row.get("title_snapshot") or "", content_md5=row.get("content_md5") or "", published_at=row.get("published_at"), last_synced_at=row.get("last_synced_at"), challenge_type=payload.get("challenge_type"), error_message=payload.get("error_message"), result=dict(payload.get("result") or payload or {}), raw_response=dict(payload.get("raw_response") or {}), created_at=row["created_at"], updated_at=row["updated_at"])

    def _read_task_envelope(self, raw_value: str | None) -> dict[str, Any]:
        payload = _json_loads(raw_value)
        if not isinstance(payload, dict):
            return {}
        if "request_payload" in payload:
            return payload
        return {"plugin_id": payload.get("plugin_id", ""), "platform_id": payload.get("platform_id") or payload.get("plugin_id") or "", "account_id": payload.get("account_id", ""), "request_payload": payload, "account_context": {}, "login_payload": {}, "validated_payload": {}, "transformed_content": {}, "result": {}, "raw_response": {}, "metadata": {}, "plugin_task_id": None}

    def _resolve_repo_id(self) -> str:
        try:
            context = get_selector().get_context()
            if context and getattr(context, "repo_id", None):
                return str(context.repo_id)
        except Exception:
            pass
        row = self._db.fetch_one("SELECT repo_id FROM repository_profile ORDER BY created_at ASC LIMIT 1")
        return str(row["repo_id"]) if row and row.get("repo_id") else "default-publish-repo"

    def _resolve_repo_root(self) -> str:
        try:
            context = get_selector().get_context()
            if context and getattr(context, "repo_root", None):
                return str(context.repo_root)
        except Exception:
            pass
        try:
            return str(self._db_path.resolve().parents[2])
        except Exception:
            return str(self._db_path.parent.resolve())

    def _ensure_repo_profile(self, repo_id: str) -> None:
        if self._db.fetch_one("SELECT repo_id FROM repository_profile WHERE repo_id = ?", (repo_id,)):
            return
        now = utcnow_iso()
        repo_root = self._resolve_repo_root()
        self._db.execute("INSERT INTO repository_profile (repo_id, repo_name, repo_root, attachment_root, repo_fingerprint, default_branch, default_locale, default_timezone, status, last_scan_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (repo_id, Path(repo_root).name or repo_id, repo_root, repo_root, _md5_text(f"{repo_id}:{repo_root}"), "main", "zh-CN", "Asia/Shanghai", "active", now, now, now))

    def _primary_target_id(self, task_id: str) -> str:
        return f"{task_id}-target-001"

    def _upsert_primary_target(self, task_id: str, plugin_id: str, platform_id: str, account_id: str, status: str, step_code: str | None, error_message: str | None, started_at: str | None, finished_at: str | None, result: dict[str, Any], created_at: str, updated_at: str) -> None:
        result = result or {}
        remote_draft_id = (
            result.get("draft_id")
            or result.get("draft_media_id")
            or result.get("media_id")
        )
        remote_article_id = (
            result.get("platform_article_id")
            or result.get("published_article_id")
        )
        self._db.execute("INSERT OR REPLACE INTO publish_task_targets (target_id, task_id, plugin_id, platform_id, account_id, target_type, status, step_code, remote_draft_id, remote_article_id, error_message, started_at, finished_at, result_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (self._primary_target_id(task_id), task_id, str(plugin_id or "").strip(), str(platform_id or plugin_id or "").strip(), str(account_id or "").strip() or None, "publish", normalize_task_status(status), step_code, remote_draft_id, remote_article_id, error_message, started_at, finished_at, _json_dumps(result), created_at, updated_at))

    def _insert_log(self, task_id: str, level: str, event_code: str, message: str, details: dict[str, Any], occurred_at: str) -> None:
        self._db.execute("INSERT INTO publish_task_logs (log_id, task_id, target_id, level, event_code, message, detail_json, occurred_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (_new_id("log"), task_id, self._primary_target_id(task_id), str(level or "info").strip().lower() or "info", str(event_code or "task_updated"), str(message or "任务已更新"), _json_dumps(details or {}), occurred_at))

    def _default_log_message(self, status: str, history_event: str | None) -> str:
        if history_event:
            return history_event
        if status == STATUS_RUNNING:
            return "任务开始执行"
        if status == STATUS_FAILED:
            return "任务执行失败"
        if status in TERMINAL_TASK_STATUSES:
            return "任务执行完成"
        return "任务已更新"


__all__ = ["PublishDBRepository"]
