"""Publish migration from memory to persistent storage."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import json

from src.main.publish.repository import PublishRepository
from src.main.infra.db import SQLiteDatabase
from src.main.migration.base import (
    BaseMigrator,
    MigrationResult,
    MigrationContext,
)


@dataclass
class PublishTaskState:
    """State of a publish task during migration."""
    task_id: str
    plugin_id: str
    account_id: str
    article_id: str
    status: str
    has_stale_data: bool = False
    requires_redraining: bool = False


@dataclass
class PublishMigrationReport:
    """Report for publish migration."""
    total_tasks: int = 0
    migrated_tasks: int = 0
    migrated_records: int = 0
    failed_tasks: int = 0
    discarded_tasks: int = 0
    task_states: dict[str, PublishTaskState] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


class PublishMigrator(BaseMigrator):
    """Migrate publish data from memory to persistent storage."""

    def __init__(self, context: MigrationContext, dry_run: bool = False) -> None:
        super().__init__(context, dry_run)
        self.publish_repo = PublishRepository()
        self.report = PublishMigrationReport()

    def get_name(self) -> str:
        return "PublishMigrator"

    def migrate(self) -> MigrationResult:
        """Execute publish migration."""
        try:
            # Get current publish tasks and records
            tasks = self.publish_repo.list_tasks()
            records = self.publish_repo.list_records()

            self.report.total_tasks = len(tasks)
            self.report.migrated_records = len(records)

            # Process each task
            for task in tasks:
                result = self._process_task(task)
                if result.success:
                    self.report.migrated_tasks += 1
                else:
                    self.report.failed_tasks += 1

            # Process records
            if not self.dry_run and self.context.runtime_db:
                self._migrate_records(records)

            # Check for legacy tasks that need to be drained
            self._check_task_drain()

            return MigrationResult(
                success=self.report.failed_tasks == 0,
                message=(
                    f"Migration complete: {self.report.migrated_tasks} tasks, "
                    f"{self.report.migrated_records} records migrated"
                ),
                details=self.report.__dict__
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Publish migration failed: {str(e)}",
                error=str(e),
                details=self.report.__dict__
            )

    def _process_task(self, task) -> MigrationResult:
        """Process a single publish task."""
        try:
            state = PublishTaskState(
                task_id=task.task_id,
                plugin_id=task.plugin_id,
                account_id=task.account_id,
                article_id=task.article_id,
                status=task.status
            )

            # Check if task has stale data or needs redraining
            if not self._is_task_compatible(task):
                state.has_stale_data = True
                state.requires_redraining = True
                self.report.warnings.append(
                    f"Task {task.task_id} has stale data and requires redraining"
                )

            self.report.task_states[task.task_id] = state

            if not self.dry_run and self.context.runtime_db:
                self._migrate_task(task)

            return MigrationResult(
                success=True,
                message=f"Task {task.task_id} processed successfully",
                details={"task_id": task.task_id, "status": state.status}
            )

        except Exception as e:
            self.report.warnings.append(f"Task {task.task_id} migration failed: {str(e)}")
            return MigrationResult(
                success=False,
                message=f"Task {task.task_id} migration failed: {str(e)}",
                error=str(e),
                details={"task_id": task.task_id}
            )

    def _is_task_compatible(self, task) -> bool:
        """Check if task is compatible with target storage."""
        # Tasks with only "in_progress" or "pending" status can be migrated
        compatible_statuses = ["in_progress", "pending", "initialized", "created"]

        # Also check if task has enough information to recreate
        has_basic_info = (
            task.plugin_id and
            task.account_id and
            task.article_id and
            hasattr(task, 'request_payload')
        )

        return task.status in compatible_statuses and has_basic_info

    def _migrate_task(self, task) -> None:
        """Migrate a task to runtime database."""
        # Insert task into publish_tasks table
        self.context.runtime_db.execute(
            """
            INSERT OR REPLACE INTO publish_tasks
            (task_id, repo_id, article_id, trigger_source, task_type,
             publish_mode, status, current_step_code, current_step_text,
             priority_code, retry_count, max_retry_count,
             challenge_type, request_payload_json, error_message,
             created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task.task_id,
                self._get_repo_id(task.article_id),  # Need to determine repo_id
                task.article_id,
                "migration",
                "publish",
                task.publish_mode,
                task.status,
                self._get_current_step_code(task),
                self._get_current_step_text(task),
                "normal",
                0,  # retry_count
                3,  # max_retry_count
                task.challenge_type,
                json.dumps(task.request_payload) if task.request_payload else None,
                task.error_message,
                task.created_at,
                task.updated_at
            )
        )

        # Insert task history as logs
        for history_entry in task.history:
            self.context.runtime_db.execute(
                """
                INSERT INTO publish_task_logs
                (task_id, level, event_code, message, detail_json, occurred_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    task.task_id,
                    self._get_log_level(history_entry),
                    self._get_event_code(history_entry),
                    self._get_message(history_entry),
                    json.dumps(history_entry.get("details", {})),
                    history_entry.get("at", task.created_at)
                )
            )

        # Insert task targets if present
        # Note: This would normally be done by the publish service
        # Here we're just creating a placeholder for migration
        self._insert_task_placeholder(task)

    def _migrate_records(self, records) -> None:
        """Migrate publish records to runtime database."""
        for record in records:
            self.context.runtime_db.execute(
                """
                INSERT OR REPLACE INTO publish_records
                (record_id, repo_id, article_id, plugin_id, platform_id,
                 account_id, task_id, publish_profile_id, version_no,
                 status, draft_id, platform_article_id, title_snapshot,
                 content_md5, published_at, result_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.record_id,
                    self._get_repo_id(record.article_id),
                    record.article_id,
                    record.plugin_id,
                    self._get_platform_id(record.plugin_id),
                    record.account_id,
                    record.task_id,
                    None,  # publish_profile_id - would need to be determined
                    1,  # version_no
                    record.status,
                    record.draft_id,
                    record.platform_article_id,
                    self._get_title_snapshot(record),
                    self._get_content_md5(record),
                    self._get_published_at(record),
                    json.dumps(record.result) if record.result else None,
                    record.created_at,
                    record.updated_at
                )
            )

    def _check_task_drain(self) -> None:
        """Check if tasks need to be drained before cutover."""
        # Count tasks in different states
        states_count = {}
        for task in self.publish_repo.list_tasks():
            status = task.status
            states_count[status] = states_count.get(status, 0) + 1

        self.report.warnings.append(
            f"Current task states: {json.dumps(states_count)}"
        )

        # Warn about tasks that need draining
        for status, count in states_count.items():
            if status in ["in_progress", "pending"]:
                self.report.warnings.append(
                    f"Found {count} {status} tasks that need to be drained"
                )
                self.report.discarded_tasks += count

    def _get_repo_id(self, article_id: str) -> str:
        """Get repo_id from article_id (simplified for migration)."""
        # In production, this would involve looking up article_id and getting its repo
        # For now, return a placeholder
        return f"repo_{hash(article_id) % 1000}"

    def _get_platform_id(self, plugin_id: str) -> str:
        """Get platform_id from plugin_id."""
        # Extract platform from plugin_id (e.g., "mp.weixin.qq.com" -> "weixin")
        if "weixin" in plugin_id.lower():
            return "weixin"
        elif "zhihu" in plugin_id.lower():
            return "zhihu"
        elif "juejin" in plugin_id.lower():
            return "juejin"
        elif "cnblogs" in plugin_id.lower():
            return "cnblogs"
        return "unknown"

    def _get_current_step_code(self, task) -> str:
        """Get current step code from task."""
        if hasattr(task, 'current_step_code'):
            return task.current_step_code
        return "initialized"

    def _get_current_step_text(self, task) -> str:
        """Get current step text from task."""
        if hasattr(task, 'current_step_text'):
            return task.current_step_text
        return "Task created"

    def _get_log_level(self, history_entry: dict) -> str:
        """Get log level from history entry."""
        # Based on status, determine appropriate log level
        status = history_entry.get("status", "")
        if status in ["success", "completed"]:
            return "info"
        elif status in ["error", "failed"]:
            return "error"
        elif status in ["warning"]:
            return "warning"
        else:
            return "debug"

    def _get_event_code(self, history_entry: dict) -> str:
        """Get event code from history entry."""
        return history_entry.get("event", "status_changed")

    def _get_message(self, history_entry: dict) -> str:
        """Get message from history entry."""
        return history_entry.get("message", "")

    def _insert_task_placeholder(self, task) -> None:
        """Insert placeholder task targets for migration."""
        # Insert placeholder target for each plugin/account combination
        self.context.runtime_db.execute(
            """
            INSERT INTO publish_task_targets
            (target_id, task_id, plugin_id, platform_id, account_id, target_type, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"target_{task.task_id}",
                task.task_id,
                task.plugin_id,
                self._get_platform_id(task.plugin_id),
                task.account_id,
                "publish",
                "pending"
            )
        )

    def _get_title_snapshot(self, record) -> str:
        """Get title snapshot from record (simplified)."""
        return record.result.get("title", "") if record.result else ""

    def _get_content_md5(self, record) -> str:
        """Get content MD5 from record (simplified)."""
        return record.result.get("content_hash", "") if record.result else ""

    def _get_published_at(self, record) -> str | None:
        """Get published_at from record."""
        return record.raw_response.get("published_at") if record.raw_response else None

    def drain_tasks(self) -> MigrationResult:
        """Drain tasks before cutover."""
        try:
            # Count tasks to drain
            tasks_to_drain = self.publish_repo.list_tasks()
            in_progress_count = len([t for t in tasks_to_drain if t.status == "in_progress"])
            pending_count = len([t for t in tasks_to_drain if t.status == "pending"])

            if in_progress_count > 0 or pending_count > 0:
                self.report.warnings.append(
                    f"Draining {in_progress_count} in-progress and {pending_count} pending tasks"
                )

                # Drain tasks by updating their status
                for task in tasks_to_drain:
                    if task.status in ["in_progress", "pending"]:
                        self.publish_repo.update_task(
                            task.task_id,
                            status="cancelled",
                            history_event="migration_drain",
                            history_details={
                                "reason": "task drain before cutover",
                                "migration_time": datetime.now(timezone.utc).isoformat()
                            }
                        )

            self.report.discarded_tasks = in_progress_count + pending_count

            return MigrationResult(
                success=True,
                message=f"Drained {in_progress_count + pending_count} tasks",
                details={
                    "drained_in_progress": in_progress_count,
                    "drained_pending": pending_count
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Task drain failed: {str(e)}",
                error=str(e)
            )

    def rollback(self) -> MigrationResult:
        """Rollback publish migration."""
        try:
            # Remove migrated tasks from database
            if not self.dry_run and self.context.runtime_db:
                # Remove tasks
                self.context.runtime_db.execute(
                    "DELETE FROM publish_task_logs WHERE task_id IN (SELECT task_id FROM publish_tasks)"
                )
                self.context.runtime_db.execute("DELETE FROM publish_tasks")
                self.context.runtime_db.execute(
                    "DELETE FROM publish_record_addresses WHERE record_id IN (SELECT record_id FROM publish_records)"
                )
                self.context.runtime_db.execute("DELETE FROM publish_records")

            return MigrationResult(
                success=True,
                message=f"Rolled back {self.report.migrated_tasks} tasks and {self.report.migrated_records} records",
                details={
                    "rollback_tasks": self.report.migrated_tasks,
                    "rollback_records": self.report.migrated_records
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Publish rollback failed: {str(e)}",
                error=str(e)
            )


__all__ = [
    "PublishTaskState",
    "PublishMigrationReport",
    "PublishMigrator",
]
