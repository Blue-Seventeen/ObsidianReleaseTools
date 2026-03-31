"""Persistent store for plugin messages using SQLite.

This module provides the persistent implementation of PluginMessageStore that stores
all plugin messages in the repository-level runtime.db.

It also provides PluginMessageResourceStore for tracking dynamic resources (like QR codes)
that can be refreshed after the message is created.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4

from src.main.infra.db import SQLiteDatabase
from src.main.plugin_manager.message_bridge import PluginMessageRecord, PluginMessageStore
from src.main.publish.tasks import utcnow_iso
from src.main.repo_context.selector import get_selector


def _new_message_id() -> str:
    """Generate a unique message ID with timestamp format."""
    from datetime import datetime
    import random
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    suffix = random.randint(1, 99)
    return f"MSG_{timestamp}_{suffix:02d}"


def _new_resource_id() -> str:
    """Generate a unique resource ID."""
    return f"res-{uuid4().hex[:12]}"


def _calculate_resource_expiry(minutes: int = 5) -> str:
    """Calculate resource expiration time.

    Args:
        minutes: Number of minutes until expiration

    Returns:
        ISO format timestamp
    """
    from datetime import datetime, timedelta
    expires = datetime.now() + timedelta(minutes=minutes)
    return expires.strftime("%Y-%m-%dT%H:%M:%S")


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


@dataclass(frozen=True)
class PluginMessageResource:
    """Dynamic resource attached to a message (e.g., QR code, captcha).

    Resources can be refreshed after the message is created, allowing plugins
    to update dynamic content like expiring QR codes.
    """
    resource_id: str
    message_id: str
    plugin_id: str
    resource_type: str  # "qr_code", "captcha", "image", etc.
    resource_data: str  # base64 encoded data or URL
    mime_type: str = "image/png"
    expires_at: str | None = None
    refresh_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        from dataclasses import asdict
        return asdict(self)

    def is_expired(self) -> bool:
        """Check if the resource has expired."""
        if not self.expires_at:
            return False
        try:
            expires = datetime.fromisoformat(self.expires_at.replace("Z", "+00:00"))
            return datetime.now(expires.tzinfo) > expires
        except Exception:
            return False


class PluginMessageResourceStore:
    """Store for dynamic message resources that can be refreshed.

    This store manages resources like QR codes that need to be updated
    after the message is created. Resources are linked to messages via
    message_id and can be refreshed by calling plugin callbacks.
    """

    def __init__(self, runtime_db_path: str | Path | None = None) -> None:
        """Initialize the resource store.

        Args:
            runtime_db_path: Optional explicit path to runtime.db. If not provided,
                           will use the shared repo context selector to get the path.
        """
        if runtime_db_path is None:
            selector = get_selector()
            runtime_db_path = selector.get_runtime_db_path()

        self._db_path = Path(runtime_db_path)
        self._db = SQLiteDatabase(self._db_path)
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        """Ensure required tables exist."""
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS plugin_message_resources (
                resource_id TEXT PRIMARY KEY,
                message_id TEXT NOT NULL,
                plugin_id TEXT NOT NULL,
                resource_type TEXT NOT NULL,
                resource_data TEXT NOT NULL,
                mime_type TEXT DEFAULT 'image/png',
                expires_at TEXT,
                refresh_count INTEGER DEFAULT 0,
                metadata_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Create indexes
        self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_plugin_message_resources_message
            ON plugin_message_resources(message_id)
        """)
        self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_plugin_message_resources_plugin
            ON plugin_message_resources(plugin_id)
        """)
        self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_plugin_message_resources_type
            ON plugin_message_resources(resource_type)
        """)

    def create_resource(
        self,
        *,
        message_id: str,
        plugin_id: str,
        resource_type: str,
        resource_data: str,
        mime_type: str = "image/png",
        expires_at: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> PluginMessageResource:
        """Create a new resource.

        Args:
            message_id: ID of the message this resource belongs to
            plugin_id: ID of the plugin that owns this resource
            resource_type: Type of resource (e.g., "qr_code", "captcha")
            resource_data: Base64 encoded data or URL
            mime_type: MIME type of the resource
            expires_at: Optional expiration timestamp (ISO format)
            metadata: Optional metadata dictionary

        Returns:
            The created resource
        """
        resource_id = _new_resource_id()
        now = utcnow_iso()

        self._db.execute(
            """INSERT INTO plugin_message_resources
               (resource_id, message_id, plugin_id, resource_type, resource_data,
                mime_type, expires_at, refresh_count, metadata_json, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)""",
            (
                resource_id,
                message_id,
                plugin_id,
                resource_type,
                resource_data,
                mime_type,
                expires_at,
                _json_dumps(metadata or {}),
                now,
                now,
            ),
        )

        return self.get_resource(resource_id)  # type: ignore

    def get_resource(self, resource_id: str) -> PluginMessageResource | None:
        """Get a resource by ID.

        Args:
            resource_id: The resource ID

        Returns:
            The resource, or None if not found
        """
        row = self._db.fetch_one(
            "SELECT * FROM plugin_message_resources WHERE resource_id = ?",
            (resource_id,),
        )
        if row is None:
            return None
        return self._row_to_resource(row)

    def get_resources_by_message(self, message_id: str) -> list[PluginMessageResource]:
        """Get all resources for a message.

        Args:
            message_id: The message ID

        Returns:
            List of resources for the message
        """
        rows = self._db.fetch_all(
            "SELECT * FROM plugin_message_resources WHERE message_id = ? ORDER BY created_at",
            (message_id,),
        )
        return [self._row_to_resource(row) for row in rows]

    def get_resources_by_type(
        self,
        message_id: str,
        resource_type: str,
    ) -> list[PluginMessageResource]:
        """Get resources for a message by type.

        Args:
            message_id: The message ID
            resource_type: The resource type to filter by

        Returns:
            List of matching resources
        """
        rows = self._db.fetch_all(
            """SELECT * FROM plugin_message_resources
               WHERE message_id = ? AND resource_type = ?
               ORDER BY created_at DESC""",
            (message_id, resource_type),
        )
        return [self._row_to_resource(row) for row in rows]

    def update_resource(
        self,
        resource_id: str,
        *,
        resource_data: str | None = None,
        expires_at: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> PluginMessageResource | None:
        """Update a resource (e.g., refresh QR code).

        Args:
            resource_id: The resource ID
            resource_data: New resource data (optional)
            expires_at: New expiration time (optional)
            metadata: New or merged metadata (optional)

        Returns:
            The updated resource, or None if not found
        """
        existing = self.get_resource(resource_id)
        if existing is None:
            return None

        now = utcnow_iso()
        new_data = resource_data if resource_data is not None else existing.resource_data
        new_expires = expires_at if expires_at is not None else existing.expires_at
        new_metadata = {**existing.metadata, **(metadata or {})}

        self._db.execute(
            """UPDATE plugin_message_resources
               SET resource_data = ?, expires_at = ?, refresh_count = refresh_count + 1,
                   metadata_json = ?, updated_at = ?
               WHERE resource_id = ?""",
            (
                new_data,
                new_expires,
                _json_dumps(new_metadata),
                now,
                resource_id,
            ),
        )

        return self.get_resource(resource_id)

    def delete_resource(self, resource_id: str) -> bool:
        """Delete a resource.

        Args:
            resource_id: The resource ID

        Returns:
            True if deleted, False if not found
        """
        existing = self.get_resource(resource_id)
        if existing is None:
            return False

        self._db.execute(
            "DELETE FROM plugin_message_resources WHERE resource_id = ?",
            (resource_id,),
        )
        return True

    def delete_resources_by_message(self, message_id: str) -> int:
        """Delete all resources for a message.

        Args:
            message_id: The message ID

        Returns:
            Number of resources deleted
        """
        resources = self.get_resources_by_message(message_id)
        for resource in resources:
            self._db.execute(
                "DELETE FROM plugin_message_resources WHERE resource_id = ?",
                (resource.resource_id,),
            )
        return len(resources)

    def cleanup_expired_resources(self) -> int:
        """Delete all expired resources.

        Returns:
            Number of resources deleted
        """
        now = utcnow_iso()
        rows = self._db.fetch_all(
            "SELECT resource_id FROM plugin_message_resources WHERE expires_at < ?",
            (now,),
        )
        for row in rows:
            self._db.execute(
                "DELETE FROM plugin_message_resources WHERE resource_id = ?",
                (row["resource_id"],),
            )
        return len(rows)

    def _row_to_resource(self, row: dict[str, Any]) -> PluginMessageResource:
        """Convert database row to PluginMessageResource."""
        return PluginMessageResource(
            resource_id=row["resource_id"],
            message_id=row["message_id"],
            plugin_id=row["plugin_id"],
            resource_type=row["resource_type"],
            resource_data=row["resource_data"],
            mime_type=row["mime_type"],
            expires_at=row["expires_at"],
            refresh_count=row["refresh_count"],
            metadata=_json_loads(row["metadata_json"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


class PluginMessageDBStore(PluginMessageStore):
    """Persistent SQLite-based store for plugin messages.

    This store consumes the shared repo context selector to determine which
    repository's runtime.db to use for storing messages.
    """

    def __init__(self, runtime_db_path: str | Path | None = None) -> None:
        """Initialize the persistent message store.

        Args:
            runtime_db_path: Optional explicit path to runtime.db. If not provided,
                           will use the shared repo context selector to get the path.
        """
        if runtime_db_path is None:
            selector = get_selector()
            runtime_db_path = selector.get_runtime_db_path()

        self._db_path = Path(runtime_db_path)
        self._db = SQLiteDatabase(self._db_path)
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        """Ensure required tables exist in the database."""
        # Create plugin_bridge_messages table (separate from runtime_db's plugin_messages)
        # This table stores messages polled from plugins via the message bridge
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS plugin_bridge_messages (
                message_id TEXT PRIMARY KEY,
                plugin_id TEXT NOT NULL,
                account_id TEXT DEFAULT '',
                task_id TEXT DEFAULT '',
                level TEXT DEFAULT 'info',
                category TEXT DEFAULT 'log',
                code TEXT DEFAULT '',
                title TEXT DEFAULT '',
                message TEXT DEFAULT '',
                detail TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                display_json TEXT DEFAULT '{}',
                action_json TEXT,
                blocks_json TEXT DEFAULT '{}',
                raw_json TEXT DEFAULT '{}'
            )
        """)

        # Create indexes
        self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_plugin_bridge_messages_plugin
            ON plugin_bridge_messages(plugin_id)
        """)
        self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_plugin_bridge_messages_status
            ON plugin_bridge_messages(status)
        """)
        self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_plugin_bridge_messages_created_at
            ON plugin_bridge_messages(created_at DESC)
        """)

        # Create plugin_bridge_message_cursors table for polling state
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS plugin_bridge_message_cursors (
                cursor_key TEXT PRIMARY KEY,
                plugin_id TEXT NOT NULL,
                account_id TEXT DEFAULT '',
                task_id TEXT DEFAULT '',
                levels_filter TEXT DEFAULT '',
                cursor_value TEXT,
                updated_at TEXT NOT NULL
            )
        """)

        # Migration: Add blocks_json column if it doesn't exist (for existing databases)
        try:
            # Check if blocks_json column exists
            columns = self._db.fetch_all("PRAGMA table_info(plugin_bridge_messages)")
            column_names = [col["name"] for col in columns]
            if "blocks_json" not in column_names:
                self._db.execute("ALTER TABLE plugin_bridge_messages ADD COLUMN blocks_json TEXT DEFAULT '{}'")
        except Exception:
            pass  # Column might already exist or table might not exist yet

    def build_cursor_key(
        self,
        *,
        plugin_id: str,
        account_id: str = "",
        task_id: str = "",
        levels: list[str] | None = None,
    ) -> tuple[str, str, str, str]:
        """Build a cursor key for polling."""
        normalized_levels = ",".join(sorted(str(level).strip().lower() for level in (levels or []) if str(level).strip()))
        return (
            str(plugin_id or "").strip(),
            str(account_id or "").strip(),
            str(task_id or "").strip(),
            normalized_levels,
        )

    def get_cursor(self, key: tuple[str, str, str, str]) -> Any:
        """Get a stored cursor value."""
        cursor_key_str = "|".join(key)
        row = self._db.fetch_one(
            "SELECT cursor_value FROM plugin_bridge_message_cursors WHERE cursor_key = ?",
            (cursor_key_str,),
        )
        if row is None:
            return None

        cursor_value = row["cursor_value"]
        if cursor_value:
            try:
                return json.loads(cursor_value)
            except json.JSONDecodeError:
                return cursor_value
        return None

    def set_cursor(self, key: tuple[str, str, str, str], cursor: Any) -> None:
        """Store a cursor value."""
        cursor_key_str = "|".join(key)
        cursor_value = json.dumps(cursor) if cursor is not None else None

        self._db.execute(
            """INSERT OR REPLACE INTO plugin_bridge_message_cursors
               (cursor_key, plugin_id, account_id, task_id, levels_filter, cursor_value, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                cursor_key_str,
                key[0],  # plugin_id
                key[1],  # account_id
                key[2],  # task_id
                key[3],  # levels_filter
                cursor_value,
                utcnow_iso(),
            ),
        )

    def upsert_messages(self, messages: list[PluginMessageRecord]) -> list[PluginMessageRecord]:
        """Insert or update messages, creating resources for dynamic content like QR codes."""
        stored: list[PluginMessageRecord] = []

        # Initialize resource store for handling QR codes and other dynamic resources
        resource_store = PluginMessageResourceStore(self._db_path)

        for message in messages:
            message_id = str(message.message_id or _new_message_id()).strip()
            if not message_id:
                message_id = _new_message_id()

            # Process blocks - create or update resources for dynamic content
            blocks = dict(message.blocks or {})
            if blocks.get("qr") and blocks.get("qr_image_base64"):
                qr_image = blocks.get("qr_image_base64", "")
                qr_title = blocks.get("qr_title", "扫码验证")
                # Use the provided expires_at from plugin, or default to 5 minutes
                qr_expires_at = blocks.get("qr_expires_at")

                if qr_image:
                    # Check if there's an existing resource for this message
                    existing_resources = resource_store.get_resources_by_type(message_id, "qr_code")

                    if existing_resources:
                        # Update the existing resource with new data
                        resource = resource_store.update_resource(
                            existing_resources[0].resource_id,
                            resource_data=qr_image,
                            expires_at=qr_expires_at or _calculate_resource_expiry(minutes=5),
                            metadata={"title": qr_title},
                        )
                        blocks["qr_resource_id"] = existing_resources[0].resource_id
                    else:
                        # Create a new resource
                        resource = resource_store.create_resource(
                            message_id=message_id,
                            plugin_id=message.plugin_id,
                            resource_type="qr_code",
                            resource_data=qr_image,
                            mime_type="image/png",
                            expires_at=qr_expires_at or _calculate_resource_expiry(minutes=5),
                            metadata={"title": qr_title},
                        )
                        blocks["qr_resource_id"] = resource.resource_id
                    # Keep the original data for backward compatibility

            self._db.execute(
                """INSERT OR REPLACE INTO plugin_bridge_messages
                   (message_id, plugin_id, account_id, task_id, level, category, code,
                    title, message, detail, created_at, status, display_json, action_json, blocks_json, raw_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    message_id,
                    str(message.plugin_id or "").strip(),
                    str(message.account_id or "").strip(),
                    str(message.task_id or "").strip(),
                    str(message.level or "info").strip().lower() or "info",
                    str(message.category or "log").strip().lower() or "log",
                    str(message.code or "").strip(),
                    str(message.title or "").strip(),
                    str(message.message or "").strip(),
                    str(message.detail or "").strip(),
                    str(message.created_at or utcnow_iso()).strip() or utcnow_iso(),
                    str(message.status or "pending").strip().lower() or "pending",
                    _json_dumps(message.display or {}),
                    _json_dumps(message.action) if message.action else None,
                    _json_dumps(blocks),
                    _json_dumps(message.raw or {}),
                ),
            )

            stored.append(self.get_message(message_id))  # type: ignore

        return stored

    def get_message(self, message_id: str) -> PluginMessageRecord | None:
        """Get a message by ID."""
        row = self._db.fetch_one(
            "SELECT * FROM plugin_bridge_messages WHERE message_id = ?",
            (message_id,),
        )
        if row is None:
            return None
        return self._row_to_message(row)

    def update_message_status(self, message_ids: list[str], status: str) -> list[PluginMessageRecord]:
        """Update status for multiple messages."""
        normalized_status = str(status or "pending").strip().lower() or "pending"

        for message_id in message_ids:
            self._db.execute(
                "UPDATE plugin_bridge_messages SET status = ? WHERE message_id = ?",
                (normalized_status, message_id),
            )

        return [
            self.get_message(message_id)  # type: ignore
            for message_id in message_ids
            if self.get_message(message_id) is not None
        ]

    def list_messages(
        self,
        *,
        plugin_id: str | None = None,
        account_id: str | None = None,
        task_id: str | None = None,
        status: str | None = None,
    ) -> list[PluginMessageRecord]:
        """List messages with optional filters."""
        conditions = []
        params = []

        if plugin_id:
            conditions.append("plugin_id = ?")
            params.append(str(plugin_id).strip())

        if account_id:
            conditions.append("account_id = ?")
            params.append(str(account_id).strip())

        if task_id:
            conditions.append("task_id = ?")
            params.append(str(task_id).strip())

        if status:
            conditions.append("status = ?")
            params.append(str(status).strip().lower())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        rows = self._db.fetch_all(
            f"SELECT * FROM plugin_bridge_messages {where_clause} ORDER BY created_at DESC",
            tuple(params),
        )

        return [self._row_to_message(row) for row in rows]

    def count_messages(
        self,
        *,
        plugin_id: str | None = None,
        account_id: str | None = None,
        task_id: str | None = None,
        status: str | None = None,
        level: str | None = None,
    ) -> int:
        """Count messages with optional filters."""
        conditions = []
        params = []

        if plugin_id:
            conditions.append("plugin_id = ?")
            params.append(str(plugin_id).strip())

        if account_id:
            conditions.append("account_id = ?")
            params.append(str(account_id).strip())

        if task_id:
            conditions.append("task_id = ?")
            params.append(str(task_id).strip())

        if status:
            conditions.append("status = ?")
            params.append(str(status).strip().lower())

        if level:
            conditions.append("level = ?")
            params.append(str(level).strip().lower())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        row = self._db.fetch_one(
            f"SELECT COUNT(*) as count FROM plugin_bridge_messages {where_clause}",
            tuple(params),
        )

        return row["count"] if row else 0

    def delete_messages(self, message_ids: list[str]) -> int:
        """Delete messages by IDs."""
        for message_id in message_ids:
            self._db.execute(
                "DELETE FROM plugin_bridge_messages WHERE message_id = ?",
                (message_id,),
            )
        return len(message_ids)

    def clear_old_messages(self, older_than: str, keep_status: str | None = None) -> int:
        """Clear messages older than a timestamp, optionally keeping certain status."""
        conditions = ["created_at < ?"]
        params = [older_than]

        if keep_status:
            conditions.append("status != ?")
            params.append(str(keep_status).strip().lower())

        where_clause = f"WHERE {' AND '.join(conditions)}"

        # Get count before delete
        row = self._db.fetch_one(
            f"SELECT COUNT(*) as count FROM plugin_bridge_messages {where_clause}",
            tuple(params),
        )
        count = row["count"] if row else 0

        # Delete
        self._db.execute(
            f"DELETE FROM plugin_bridge_messages {where_clause}",
            tuple(params),
        )

        return count

    def _row_to_message(self, row: dict[str, Any]) -> PluginMessageRecord:
        """Convert database row to PluginMessageRecord."""
        return PluginMessageRecord(
            message_id=row["message_id"],
            plugin_id=row["plugin_id"],
            account_id=row["account_id"],
            task_id=row["task_id"],
            level=row["level"],
            category=row["category"],
            code=row["code"],
            title=row["title"],
            message=row["message"],
            detail=row["detail"],
            created_at=row["created_at"],
            status=row["status"],
            display=_json_loads(row["display_json"]),
            action=_json_loads(row["action_json"]) if row["action_json"] else None,
            blocks=_json_loads(row.get("blocks_json", "{}")),
            raw=_json_loads(row["raw_json"]),
        )


__all__ = ["PluginMessageDBStore", "PluginMessageResource", "PluginMessageResourceStore"]
