"""Audit log and backup management for system settings.

This module provides:
- Configuration change history tracking
- Backup creation and restoration
- Operation log recording
- Audit trail for compliance

The audit tables are stored in ``res/db/system_runtime.db``. The legacy
``res/runtime/audit.db`` file is no longer the authoritative store.
"""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from src.main.infra.db import SQLiteDatabase


class AuditAction(str, Enum):
    """Types of audit actions."""

    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    BACKUP = "backup"
    RESTORE = "restore"
    RESET = "reset"
    EXPORT = "export"
    IMPORT = "import"


class AuditCategory(str, Enum):
    """Categories of audited resources."""

    GLOBAL_CONFIG = "global_config"
    PLUGIN_CONFIG = "plugin_config"
    SYSTEM_SETTING = "system_setting"
    ACCOUNT = "account"
    POLICY = "policy"
    BACKUP = "backup"
    CACHE = "cache"
    DATABASE = "database"


@dataclass
class AuditEntry:
    """Single audit log entry."""

    id: int | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    action: AuditAction = AuditAction.READ
    category: AuditCategory = AuditCategory.SYSTEM_SETTING
    resource_id: str = ""
    user: str = "system"
    changes: dict[str, Any] = field(default_factory=dict)
    old_values: dict[str, Any] = field(default_factory=dict)
    new_values: dict[str, Any] = field(default_factory=dict)
    ip_address: str = ""
    user_agent: str = ""
    success: bool = True
    error_message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value,
            "category": self.category.value,
            "resourceId": self.resource_id,
            "user": self.user,
            "changes": deepcopy(self.changes),
            "oldValues": deepcopy(self.old_values),
            "newValues": deepcopy(self.new_values),
            "ipAddress": self.ip_address,
            "userAgent": self.user_agent,
            "success": self.success,
            "errorMessage": self.error_message,
        }


@dataclass
class BackupMetadata:
    """Metadata for a configuration backup."""

    backup_id: str
    created_at: datetime
    version: str
    description: str = ""
    file_count: int = 0
    total_size_bytes: int = 0
    config_files: list[str] = field(default_factory=list)
    includes_global_config: bool = False
    includes_plugin_configs: bool = False
    includes_accounts: bool = False

    @property
    def size_mb(self) -> float:
        return self.total_size_bytes / (1024 * 1024)

    def to_dict(self) -> dict[str, Any]:
        return {
            "backupId": self.backup_id,
            "createdAt": self.created_at.isoformat(),
            "version": self.version,
            "description": self.description,
            "fileCount": self.file_count,
            "totalSizeBytes": self.total_size_bytes,
            "sizeMb": self.size_mb,
            "configFiles": list(self.config_files),
            "includesGlobalConfig": self.includes_global_config,
            "includesPluginConfigs": self.includes_plugin_configs,
            "includesAccounts": self.includes_accounts,
        }


# Audit schema fragment stored in system_runtime.db
_AUDIT_DB_SCHEMA = """
-- Audit log table
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    action TEXT NOT NULL,
    category TEXT NOT NULL,
    resource_id TEXT NOT NULL DEFAULT '',
    user TEXT NOT NULL DEFAULT 'system',
    changes TEXT NOT NULL DEFAULT '{}',
    old_values TEXT NOT NULL DEFAULT '{}',
    new_values TEXT NOT NULL DEFAULT '{}',
    ip_address TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT '',
    success INTEGER NOT NULL DEFAULT 1,
    error_message TEXT NOT NULL DEFAULT ''
);

-- Backup metadata table
CREATE TABLE IF NOT EXISTS backup_metadata (
    backup_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    version TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    file_count INTEGER NOT NULL DEFAULT 0,
    total_size_bytes INTEGER NOT NULL DEFAULT 0,
    config_files TEXT NOT NULL DEFAULT '[]',
    includes_global_config INTEGER NOT NULL DEFAULT 0,
    includes_plugin_configs INTEGER NOT NULL DEFAULT 0,
    includes_accounts INTEGER NOT NULL DEFAULT 0
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_category ON audit_log(category);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_resource ON audit_log(resource_id);
CREATE INDEX IF NOT EXISTS idx_backup_created ON backup_metadata(created_at DESC);
"""


class ConfigAuditor:
    """Auditor for configuration changes."""

    def __init__(self, db_path: str | Path, retention_days: int = 30) -> None:
        """Initialize the auditor.

        Args:
            db_path: Path to the audit database
            retention_days: Number of days to retain audit logs
        """
        self.db_path = Path(db_path)
        self.retention_days = retention_days
        self._db = SQLiteDatabase(self.db_path)
        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        """Ensure the audit database is initialized."""
        if not self.db_path.exists():
            self._db.initialize(schema_sql=_AUDIT_DB_SCHEMA)

    def log_change(
        self,
        action: AuditAction | str,
        category: AuditCategory | str,
        resource_id: str = "",
        *,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        user: str = "system",
        ip_address: str = "",
        user_agent: str = "",
        success: bool = True,
        error_message: str = "",
    ) -> AuditEntry:
        """Log a configuration change.

        Args:
            action: The action performed
            category: The category of the resource
            resource_id: Identifier for the affected resource
            old_values: Values before the change
            new_values: Values after the change
            user: User who made the change
            ip_address: IP address of the user
            user_agent: User agent string
            success: Whether the operation succeeded
            error_message: Error message if failed

        Returns:
            The created audit entry
        """
        # Convert enum values to strings
        action_str = action.value if isinstance(action, AuditAction) else str(action)
        category_str = category.value if isinstance(category, AuditCategory) else str(category)

        # Calculate changes
        old_vals = deepcopy(old_values or {})
        new_vals = deepcopy(new_values or {})
        changes = self._calculate_changes(old_vals, new_vals)

        entry = AuditEntry(
            timestamp=datetime.now(timezone.utc),
            action=AuditAction(action_str),
            category=AuditCategory(category_str),
            resource_id=resource_id,
            user=user,
            changes=changes,
            old_values=old_vals,
            new_values=new_vals,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            error_message=error_message,
        )

        # Insert into database
        with self._db.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO audit_log (
                    timestamp, action, category, resource_id, user,
                    changes, old_values, new_values,
                    ip_address, user_agent, success, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.timestamp.isoformat(),
                    entry.action.value,
                    entry.category.value,
                    entry.resource_id,
                    entry.user,
                    json.dumps(entry.changes, ensure_ascii=False),
                    json.dumps(entry.old_values, ensure_ascii=False),
                    json.dumps(entry.new_values, ensure_ascii=False),
                    entry.ip_address,
                    entry.user_agent,
                    1 if entry.success else 0,
                    entry.error_message,
                ),
            )
            entry.id = cursor.lastrowid

        return entry

    def _calculate_changes(
        self,
        old_values: dict[str, Any],
        new_values: dict[str, Any],
    ) -> dict[str, dict[str, Any]]:
        """Calculate the differences between old and new values."""
        changes: dict[str, dict[str, Any]] = {}
        all_keys = set(old_values.keys()) | set(new_values.keys())

        for key in all_keys:
            old_val = old_values.get(key)
            new_val = new_values.get(key)

            if old_val != new_val:
                changes[key] = {
                    "old": old_val,
                    "new": new_val,
                }

        return changes

    def get_audit_log(
        self,
        *,
        category: AuditCategory | str | None = None,
        action: AuditAction | str | None = None,
        resource_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEntry]:
        """Query the audit log.

        Args:
            category: Filter by category
            action: Filter by action
            resource_id: Filter by resource ID
            limit: Maximum number of entries to return
            offset: Offset for pagination

        Returns:
            List of audit entries
        """
        conditions = []
        params = []

        if category:
            category_str = category.value if isinstance(category, AuditCategory) else str(category)
            conditions.append("category = ?")
            params.append(category_str)

        if action:
            action_str = action.value if isinstance(action, AuditAction) else str(action)
            conditions.append("action = ?")
            params.append(action_str)

        if resource_id:
            conditions.append("resource_id = ?")
            params.append(resource_id)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        sql = f"""
            SELECT * FROM audit_log
            {where_clause}
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        """

        rows = self._db.fetch_all(sql, params + [limit, offset])

        entries = []
        for row in rows:
            entry = AuditEntry(
                id=row["id"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                action=AuditAction(row["action"]),
                category=AuditCategory(row["category"]),
                resource_id=row["resource_id"],
                user=row["user"],
                changes=json.loads(row["changes"]) if row["changes"] else {},
                old_values=json.loads(row["old_values"]) if row["old_values"] else {},
                new_values=json.loads(row["new_values"]) if row["new_values"] else {},
                ip_address=row["ip_address"],
                user_agent=row["user_agent"],
                success=bool(row["success"]),
                error_message=row["error_message"],
            )
            entries.append(entry)

        return entries

    def get_audit_summary(self, days: int = 7) -> dict[str, Any]:
        """Get a summary of audit activity.

        Args:
            days: Number of days to include in the summary

        Returns:
            Summary statistics
        """
        sql = """
            SELECT
                COUNT(*) as total_entries,
                COUNT(DISTINCT user) as unique_users,
                COUNT(DISTINCT resource_id) as unique_resources,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_operations
            FROM audit_log
            WHERE timestamp >= datetime('now', '-' || ? || ' days')
        """

        row = self._db.fetch_one(sql, [days])
        if not row:
            return {
                "totalEntries": 0,
                "uniqueUsers": 0,
                "uniqueResources": 0,
                "failedOperations": 0,
                "days": days,
            }

        return {
            "totalEntries": row["total_entries"],
            "uniqueUsers": row["unique_users"],
            "uniqueResources": row["unique_resources"],
            "failedOperations": row["failed_operations"],
            "days": days,
        }

    def cleanup_old_logs(self) -> int:
        """Remove audit logs older than retention period.

        Returns:
            Number of entries deleted
        """
        sql = """
            DELETE FROM audit_log
            WHERE timestamp < datetime('now', '-' || ? || ' days')
        """

        with self._db.transaction() as conn:
            cursor = conn.execute(sql, [self.retention_days])
            deleted_count = cursor.rowcount

        return deleted_count


class BackupManager:
    """Manager for configuration backups."""

    def __init__(
        self,
        db_path: str | Path,
        backup_dir: str | Path,
        auditor: ConfigAuditor | None = None,
    ) -> None:
        """Initialize the backup manager.

        Args:
            db_path: Path to the audit database
            backup_dir: Directory to store backups
            auditor: Optional auditor for logging backup operations
        """
        self.db_path = Path(db_path)
        self.backup_dir = Path(backup_dir)
        self.auditor = auditor
        self._db = SQLiteDatabase(self.db_path)

        # Ensure backup directory exists
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        # Ensure database schema is initialized
        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        """Ensure the audit database has the required schema."""
        if not self.db_path.exists():
            self._db.initialize(schema_sql=_AUDIT_DB_SCHEMA)

    def create_backup(
        self,
        config_dir: str | Path,
        description: str = "",
        version: str = "v0.1.0-Beta",
        include_global: bool = True,
        include_plugins: bool = True,
        include_accounts: bool = False,
    ) -> BackupMetadata:
        """Create a backup of configuration files.

        Args:
            config_dir: Directory containing configuration files
            description: Optional description for the backup
            version: Version string
            include_global: Include global configuration
            include_plugins: Include plugin configurations
            include_accounts: Include account data (if available)

        Returns:
            Metadata for the created backup
        """
        from src.main.config.catalog import get_supported_config_files

        backup_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_path = self.backup_dir / f"backup_{backup_id}"
        backup_path.mkdir(parents=True, exist_ok=True)

        config_files_to_backup = []
        file_count = 0
        total_size = 0

        config_path = Path(config_dir)

        # Backup configuration files
        for file_name in get_supported_config_files():
            source_file = config_path / file_name
            if source_file.exists():
                dest_file = backup_path / file_name
                dest_file.write_bytes(source_file.read_bytes())
                config_files_to_backup.append(file_name)
                file_count += 1
                total_size += source_file.stat().st_size

        metadata = BackupMetadata(
            backup_id=backup_id,
            created_at=datetime.now(timezone.utc),
            version=version,
            description=description or f"Backup created at {datetime.now(timezone.utc).isoformat()}",
            file_count=file_count,
            total_size_bytes=total_size,
            config_files=config_files_to_backup,
            includes_global_config=include_global,
            includes_plugin_configs=include_plugins,
            includes_accounts=include_accounts,
        )

        # Save metadata
        self._save_backup_metadata(metadata)

        # Log the backup operation
        if self.auditor:
            self.auditor.log_change(
                action=AuditAction.BACKUP,
                category=AuditCategory.BACKUP,
                resource_id=backup_id,
                new_values={"files": config_files_to_backup, "size_bytes": total_size},
                user="system",
            )

        return metadata

    def _save_backup_metadata(self, metadata: BackupMetadata) -> None:
        """Save backup metadata to database."""
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO backup_metadata (
                    backup_id, created_at, version, description,
                    file_count, total_size_bytes, config_files,
                    includes_global_config, includes_plugin_configs, includes_accounts
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    metadata.backup_id,
                    metadata.created_at.isoformat(),
                    metadata.version,
                    metadata.description,
                    metadata.file_count,
                    metadata.total_size_bytes,
                    json.dumps(metadata.config_files, ensure_ascii=False),
                    1 if metadata.includes_global_config else 0,
                    1 if metadata.includes_plugin_configs else 0,
                    1 if metadata.includes_accounts else 0,
                ),
            )

    def list_backups(self, limit: int = 50) -> list[BackupMetadata]:
        """List available backups.

        Args:
            limit: Maximum number of backups to return

        Returns:
            List of backup metadata
        """
        sql = """
            SELECT * FROM backup_metadata
            ORDER BY created_at DESC
            LIMIT ?
        """

        rows = self._db.fetch_all(sql, [limit])

        backups = []
        for row in rows:
            metadata = BackupMetadata(
                backup_id=row["backup_id"],
                created_at=datetime.fromisoformat(row["created_at"]),
                version=row["version"],
                description=row["description"],
                file_count=row["file_count"],
                total_size_bytes=row["total_size_bytes"],
                config_files=json.loads(row["config_files"]) if row["config_files"] else [],
                includes_global_config=bool(row["includes_global_config"]),
                includes_plugin_configs=bool(row["includes_plugin_configs"]),
                includes_accounts=bool(row["includes_accounts"]),
            )
            backups.append(metadata)

        return backups

    def get_backup(self, backup_id: str) -> BackupMetadata | None:
        """Get metadata for a specific backup.

        Args:
            backup_id: The backup identifier

        Returns:
            Backup metadata or None if not found
        """
        sql = "SELECT * FROM backup_metadata WHERE backup_id = ?"
        row = self._db.fetch_one(sql, [backup_id])

        if not row:
            return None

        return BackupMetadata(
            backup_id=row["backup_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            version=row["version"],
            description=row["description"],
            file_count=row["file_count"],
            total_size_bytes=row["total_size_bytes"],
            config_files=json.loads(row["config_files"]) if row["config_files"] else [],
            includes_global_config=bool(row["includes_global_config"]),
            includes_plugin_configs=bool(row["includes_plugin_configs"]),
            includes_accounts=bool(row["includes_accounts"]),
        )

    def restore_backup(
        self,
        backup_id: str,
        config_dir: str | Path,
    ) -> bool:
        """Restore a backup.

        Args:
            backup_id: The backup identifier
            config_dir: Directory to restore configuration files to

        Returns:
            True if successful, False otherwise
        """
        metadata = self.get_backup(backup_id)
        if not metadata:
            return False

        backup_path = self.backup_dir / f"backup_{backup_id}"
        if not backup_path.exists():
            return False

        config_path = Path(config_dir)
        config_path.mkdir(parents=True, exist_ok=True)

        try:
            # Restore each configuration file
            for file_name in metadata.config_files:
                source_file = backup_path / file_name
                if source_file.exists():
                    dest_file = config_path / file_name
                    dest_file.write_bytes(source_file.read_bytes())

            # Log the restore operation
            if self.auditor:
                self.auditor.log_change(
                    action=AuditAction.RESTORE,
                    category=AuditCategory.BACKUP,
                    resource_id=backup_id,
                    new_values={"restored_files": metadata.config_files},
                    user="system",
                )

            return True
        except Exception as e:
            if self.auditor:
                self.auditor.log_change(
                    action=AuditAction.RESTORE,
                    category=AuditCategory.BACKUP,
                    resource_id=backup_id,
                    success=False,
                    error_message=str(e),
                    user="system",
                )
            return False

    def delete_backup(self, backup_id: str) -> bool:
        """Delete a backup.

        Args:
            backup_id: The backup identifier

        Returns:
            True if successful, False otherwise
        """
        backup_path = self.backup_dir / f"backup_{backup_id}"

        try:
            # Delete backup files
            if backup_path.exists():
                for item in backup_path.iterdir():
                    item.unlink()
                backup_path.rmdir()

            # Delete metadata
            with self._db.transaction() as conn:
                conn.execute("DELETE FROM backup_metadata WHERE backup_id = ?", [backup_id])

            # Log the deletion
            if self.auditor:
                self.auditor.log_change(
                    action=AuditAction.DELETE,
                    category=AuditCategory.BACKUP,
                    resource_id=backup_id,
                    user="system",
                )

            return True
        except Exception:
            return False

    def get_latest_backup(self) -> BackupMetadata | None:
        """Get the most recent backup.

        Returns:
            Most recent backup metadata or None if no backups exist
        """
        backups = self.list_backups(limit=1)
        return backups[0] if backups else None
