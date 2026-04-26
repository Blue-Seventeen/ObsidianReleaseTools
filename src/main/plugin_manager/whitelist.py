"""Plugin installation whitelist management.

This module provides:
- CRUD operations for plugin whitelist (md5 hashes)
- Whitelist validation for uploaded plugin packages
- Install log recording
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from src.main.infra.db import SQLiteDatabase


def _utcnow_iso() -> str:
    """Return current UTC time in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def _compute_md5(file_path: Path) -> str:
    """Compute MD5 hash of a file.

    Args:
        file_path: Path to the file

    Returns:
        Lowercase hex MD5 hash string
    """
    md5_hash = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            md5_hash.update(chunk)
    return md5_hash.hexdigest().lower()


@dataclass(frozen=True)
class WhitelistEntry:
    """Represents a whitelist entry for an allowed plugin package."""

    id: int
    md5_hash: str
    plugin_id: str | None = None
    plugin_name: str | None = None
    version: str | None = None
    source: str = "manual"
    status: str = "active"
    note: str | None = None
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "md5Hash": self.md5_hash,
            "pluginId": self.plugin_id,
            "pluginName": self.plugin_name,
            "version": self.version,
            "source": self.source,
            "status": self.status,
            "note": self.note,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
        }


@dataclass(frozen=True)
class InstallLogEntry:
    """Represents a plugin installation log entry."""

    id: int
    plugin_id: str
    plugin_name: str | None = None
    version: str | None = None
    md5_hash: str | None = None
    install_type: str = "upload"
    status: str = "success"
    file_size_bytes: int | None = None
    error_message: str | None = None
    installed_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "pluginId": self.plugin_id,
            "pluginName": self.plugin_name,
            "version": self.version,
            "md5Hash": self.md5_hash,
            "installType": self.install_type,
            "status": self.status,
            "fileSizeBytes": self.file_size_bytes,
            "errorMessage": self.error_message,
            "installedAt": self.installed_at,
        }


class PluginWhitelistRepository:
    """Repository for managing plugin installation whitelist."""

    def __init__(self, db_path: str | Path) -> None:
        """Initialize the repository.

        Args:
            db_path: Path to the system_runtime.db database file
        """
        self._db = SQLiteDatabase(db_path)
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        """Ensure the database schema is initialized."""
        schema_path = (
            Path(__file__).resolve().parents[3]
            / "res"
            / "schema"
            / "system_runtime_db_schema.sql"
        )
        if schema_path.exists():
            self._db.execute_script_file(schema_path)

    # ========== Whitelist CRUD ==========

    def add_to_whitelist(
        self,
        md5_hash: str,
        *,
        plugin_id: str | None = None,
        plugin_name: str | None = None,
        version: str | None = None,
        source: str = "manual",
        note: str | None = None,
    ) -> WhitelistEntry:
        """Add an MD5 hash to the whitelist.

        Args:
            md5_hash: The MD5 hash of the plugin zip file
            plugin_id: Optional plugin identifier
            plugin_name: Optional plugin display name
            version: Optional plugin version
            source: Source of the whitelist entry (manual/official/marketplace/git)
            note: Optional note

        Returns:
            The created whitelist entry
        """
        now = _utcnow_iso()
        normalized_hash = md5_hash.lower().strip()

        self._db.execute(
            """
            INSERT INTO plugin_whitelist (md5_hash, plugin_id, plugin_name, version, source, note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (normalized_hash, plugin_id, plugin_name, version, source, note, now, now),
        )

        row = self._db.fetch_one(
            "SELECT * FROM plugin_whitelist WHERE md5_hash = ?",
            (normalized_hash,),
        )
        return self._row_to_entry(row)

    def remove_from_whitelist(self, md5_hash: str) -> bool:
        """Remove an MD5 hash from the whitelist.

        Args:
            md5_hash: The MD5 hash to remove

        Returns:
            True if the entry was removed, False if not found
        """
        normalized_hash = md5_hash.lower().strip()
        row = self._db.fetch_one(
            "SELECT id FROM plugin_whitelist WHERE md5_hash = ?",
            (normalized_hash,),
        )
        if not row:
            return False

        self._db.execute(
            "DELETE FROM plugin_whitelist WHERE md5_hash = ?",
            (normalized_hash,),
        )
        return True

    def update_whitelist_entry(
        self,
        md5_hash: str,
        *,
        plugin_id: str | None = None,
        plugin_name: str | None = None,
        version: str | None = None,
        status: str | None = None,
        note: str | None = None,
    ) -> WhitelistEntry | None:
        """Update a whitelist entry.

        Args:
            md5_hash: The MD5 hash to update
            plugin_id: New plugin ID (or None to keep existing)
            plugin_name: New plugin name (or None to keep existing)
            version: New version (or None to keep existing)
            status: New status (or None to keep existing)
            note: New note (or None to keep existing)

        Returns:
            The updated entry, or None if not found
        """
        normalized_hash = md5_hash.lower().strip()
        row = self._db.fetch_one(
            "SELECT * FROM plugin_whitelist WHERE md5_hash = ?",
            (normalized_hash,),
        )
        if not row:
            return None

        now = _utcnow_iso()
        updates = ["updated_at = ?"]
        params: list[Any] = [now]

        if plugin_id is not None:
            updates.append("plugin_id = ?")
            params.append(plugin_id)
        if plugin_name is not None:
            updates.append("plugin_name = ?")
            params.append(plugin_name)
        if version is not None:
            updates.append("version = ?")
            params.append(version)
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if note is not None:
            updates.append("note = ?")
            params.append(note)

        params.append(normalized_hash)
        self._db.execute(
            f"UPDATE plugin_whitelist SET {', '.join(updates)} WHERE md5_hash = ?",
            tuple(params),
        )

        row = self._db.fetch_one(
            "SELECT * FROM plugin_whitelist WHERE md5_hash = ?",
            (normalized_hash,),
        )
        return self._row_to_entry(row) if row else None

    def get_whitelist_entry(self, md5_hash: str) -> WhitelistEntry | None:
        """Get a whitelist entry by MD5 hash.

        Args:
            md5_hash: The MD5 hash to look up

        Returns:
            The whitelist entry, or None if not found
        """
        normalized_hash = md5_hash.lower().strip()
        row = self._db.fetch_one(
            "SELECT * FROM plugin_whitelist WHERE md5_hash = ?",
            (normalized_hash,),
        )
        return self._row_to_entry(row) if row else None

    def list_whitelist(
        self,
        *,
        status: str | None = None,
        source: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[WhitelistEntry]:
        """List whitelist entries with optional filters.

        Args:
            status: Filter by status (active/disabled/revoked)
            source: Filter by source (manual/official/marketplace/git)
            limit: Maximum number of entries to return
            offset: Number of entries to skip

        Returns:
            List of whitelist entries
        """
        conditions = []
        params: list[Any] = []

        if status:
            conditions.append("status = ?")
            params.append(status)
        if source:
            conditions.append("source = ?")
            params.append(source)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.extend([limit, offset])

        rows = self._db.fetch_all(
            f"""
            SELECT * FROM plugin_whitelist
            {where_clause}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
            """,
            tuple(params),
        )
        return [self._row_to_entry(row) for row in rows]

    def count_whitelist(
        self,
        *,
        status: str | None = None,
        source: str | None = None,
    ) -> int:
        """Count whitelist entries with optional filters."""
        conditions = []
        params: list[Any] = []

        if status:
            conditions.append("status = ?")
            params.append(status)
        if source:
            conditions.append("source = ?")
            params.append(source)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        row = self._db.fetch_one(
            f"SELECT COUNT(*) as count FROM plugin_whitelist {where_clause}",
            tuple(params),
        )
        return row["count"] if row else 0

    # ========== Validation ==========

    def is_hash_allowed(self, md5_hash: str) -> bool:
        """Check if an MD5 hash is in the whitelist and active.

        Args:
            md5_hash: The MD5 hash to check

        Returns:
            True if the hash is whitelisted and active
        """
        normalized_hash = md5_hash.lower().strip()
        row = self._db.fetch_one(
            "SELECT id FROM plugin_whitelist WHERE md5_hash = ? AND status = 'active'",
            (normalized_hash,),
        )
        return row is not None

    def validate_file(self, file_path: Path) -> tuple[bool, str, str]:
        """Validate a file against the whitelist.

        Args:
            file_path: Path to the file to validate

        Returns:
            Tuple of (is_valid, md5_hash, error_message)
        """
        if not file_path.exists():
            return False, "", f"File not found: {file_path}"

        md5_hash = _compute_md5(file_path)
        if self.is_hash_allowed(md5_hash):
            return True, md5_hash, ""

        return False, md5_hash, f"插件包不在白名单中 (MD5: {md5_hash})"

    # ========== Install Logs ==========

    def log_install(
        self,
        plugin_id: str,
        *,
        plugin_name: str | None = None,
        version: str | None = None,
        md5_hash: str | None = None,
        install_type: str = "upload",
        status: str = "success",
        file_size_bytes: int | None = None,
        error_message: str | None = None,
    ) -> InstallLogEntry:
        """Log a plugin installation attempt.

        Args:
            plugin_id: The plugin identifier
            plugin_name: Optional plugin display name
            version: Optional plugin version
            md5_hash: Optional MD5 hash of the installed package
            install_type: Type of installation (upload/git/marketplace)
            status: Status of the installation (success/failed/rolled_back)
            file_size_bytes: Optional file size in bytes
            error_message: Optional error message if failed

        Returns:
            The created log entry
        """
        now = _utcnow_iso()
        self._db.execute(
            """
            INSERT INTO plugin_install_logs
            (plugin_id, plugin_name, version, md5_hash, install_type, status, file_size_bytes, error_message, installed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (plugin_id, plugin_name, version, md5_hash, install_type, status, file_size_bytes, error_message, now),
        )

        row = self._db.fetch_one(
            "SELECT * FROM plugin_install_logs WHERE id = last_insert_rowid()",
            (),
        )
        return self._row_to_log_entry(row)

    def list_install_logs(
        self,
        *,
        plugin_id: str | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[InstallLogEntry]:
        """List installation logs with optional filters.

        Args:
            plugin_id: Filter by plugin ID
            status: Filter by status
            limit: Maximum number of entries to return
            offset: Number of entries to skip

        Returns:
            List of install log entries
        """
        conditions = []
        params: list[Any] = []

        if plugin_id:
            conditions.append("plugin_id = ?")
            params.append(plugin_id)
        if status:
            conditions.append("status = ?")
            params.append(status)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.extend([limit, offset])

        rows = self._db.fetch_all(
            f"""
            SELECT * FROM plugin_install_logs
            {where_clause}
            ORDER BY installed_at DESC
            LIMIT ? OFFSET ?
            """,
            tuple(params),
        )
        return [self._row_to_log_entry(row) for row in rows]

    # ========== Helpers ==========

    def _row_to_entry(self, row: dict[str, Any]) -> WhitelistEntry:
        """Convert a database row to WhitelistEntry."""
        return WhitelistEntry(
            id=row["id"],
            md5_hash=row["md5_hash"],
            plugin_id=row.get("plugin_id"),
            plugin_name=row.get("plugin_name"),
            version=row.get("version"),
            source=row.get("source", "manual"),
            status=row.get("status", "active"),
            note=row.get("note"),
            created_at=row.get("created_at", ""),
            updated_at=row.get("updated_at", ""),
        )

    def _row_to_log_entry(self, row: dict[str, Any]) -> InstallLogEntry:
        """Convert a database row to InstallLogEntry."""
        return InstallLogEntry(
            id=row["id"],
            plugin_id=row["plugin_id"],
            plugin_name=row.get("plugin_name"),
            version=row.get("version"),
            md5_hash=row.get("md5_hash"),
            install_type=row.get("install_type", "upload"),
            status=row.get("status", "success"),
            file_size_bytes=row.get("file_size_bytes"),
            error_message=row.get("error_message"),
            installed_at=row.get("installed_at", ""),
        )


__all__ = [
    "PluginWhitelistRepository",
    "WhitelistEntry",
    "InstallLogEntry",
    "_compute_md5",
]
