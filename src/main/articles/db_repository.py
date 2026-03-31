"""Persistent article repository using runtime.db.

This module provides database-backed storage for article records,
consuming the shared repo context for runtime database selection.
"""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.main.articles.models import (
    ArticleIdentity,
    ArticlePathRecord,
    ArticleRecord,
)
from src.main.repo_context.accessor import ArticlesAccessor


class DatabaseArticleRepository:
    """Database-backed article repository using runtime.db.

    This repository consumes the shared repo context through ArticlesAccessor
    to determine the correct runtime database path for the current active
    repository.
    """

    def __init__(self, accessor: ArticlesAccessor | None = None, lazy_init: bool = True) -> None:
        self.accessor = accessor or ArticlesAccessor()
        self._schema_initialized = False
        if not lazy_init:
            self._init_schema()

    def _ensure_schema(self) -> None:
        """Ensure database schema is initialized."""
        if not self._schema_initialized:
            self._init_schema()
            self._schema_initialized = True

    def _get_db_path(self) -> str:
        """Get runtime database path from shared context."""
        return self.accessor.get_runtime_db_path()

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory."""
        db_path = self._get_db_path()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        """Initialize database schema if not exists."""
        with self._get_connection() as conn:
            # Articles table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id TEXT UNIQUE,
                    current_path TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content_md5 TEXT NOT NULL,
                    status TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    tags_json TEXT,
                    marker_name TEXT,
                    marker_version INTEGER,
                    metadata_content_md5 TEXT,
                    published_platforms_json TEXT,
                    has_metadata_block INTEGER DEFAULT 0,
                    content_updated INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    repo_id TEXT NOT NULL,
                    UNIQUE(article_id, repo_id),
                    UNIQUE(current_path, repo_id)
                )
            """)

            # Path history table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS article_path_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id TEXT NOT NULL,
                    path TEXT NOT NULL,
                    is_current INTEGER DEFAULT 0,
                    is_deleted INTEGER DEFAULT 0,
                    first_seen_at TEXT NOT NULL DEFAULT (datetime('now')),
                    last_seen_at TEXT NOT NULL DEFAULT (datetime('now')),
                    repo_id TEXT NOT NULL,
                    UNIQUE(article_id, path, repo_id),
                    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE
                )
            """)

            # Indexes
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_article_id
                ON articles(article_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_current_path
                ON articles(current_path)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_status
                ON articles(status)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_path_history_article_id
                ON article_path_history(article_id)
            """)

            conn.commit()

    def _get_repo_id(self) -> str:
        """Get current repository ID from context."""
        return self.accessor.get_repository_id()

    def list_articles(self) -> tuple[ArticleRecord, ...]:
        """List all articles for current repository."""
        self._ensure_schema()
        repo_id = self._get_repo_id()

        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM articles
                WHERE repo_id = ?
                ORDER BY current_path, id
            """, (repo_id,))

            return tuple(self._row_to_record(row) for row in cursor.fetchall())

    def get_by_article_id(self, article_id: str) -> ArticleRecord | None:
        """Get article by article_id."""
        self._ensure_schema()
        repo_id = self._get_repo_id()

        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM articles
                WHERE article_id = ? AND repo_id = ?
            """, (article_id, repo_id))

            row = cursor.fetchone()
            if row is None:
                return None

            return self._row_to_record(row)

    def get_by_path(self, path: str) -> ArticleRecord | None:
        """Get article by current path."""
        self._ensure_schema()
        repo_id = self._get_repo_id()

        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM articles
                WHERE current_path = ? AND repo_id = ?
            """, (path, repo_id))

            row = cursor.fetchone()
            if row is None:
                return None

            return self._row_to_record(row)

    def list_paths(self, article_id: str) -> tuple[ArticlePathRecord, ...]:
        """List all path records for an article."""
        self._ensure_schema()
        repo_id = self._get_repo_id()

        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM article_path_history
                WHERE article_id = ? AND repo_id = ?
                ORDER BY path
            """, (article_id, repo_id))

            return tuple(
                ArticlePathRecord(
                    article_id=row["article_id"],
                    path=row["path"],
                    is_current=bool(row["is_current"]),
                    is_deleted=bool(row["is_deleted"]),
                )
                for row in cursor.fetchall()
            )

    def upsert_identity(self, identity: ArticleIdentity) -> ArticleRecord:
        """Insert or update article from identity."""
        self._ensure_schema()
        repo_id = self._get_repo_id()

        with self._get_connection() as conn:
            # Check for existing record
            existing = None
            if identity.article_id:
                cursor = conn.execute("""
                    SELECT * FROM articles
                    WHERE article_id = ? AND repo_id = ?
                """, (identity.article_id, repo_id))
                row = cursor.fetchone()
                if row:
                    existing = self._row_to_record(row)

            if not existing:
                cursor = conn.execute("""
                    SELECT * FROM articles
                    WHERE current_path = ? AND repo_id = ?
                """, (identity.current_path, repo_id))
                row = cursor.fetchone()
                if row:
                    existing = self._row_to_record(row)

            record_id = existing.id if existing else None

            # Upsert article record
            if record_id:
                conn.execute("""
                    UPDATE articles SET
                        article_id = ?,
                        current_path = ?,
                        title = ?,
                        content_md5 = ?,
                        status = ?,
                        updated_at = ?,
                        tags_json = ?,
                        marker_name = ?,
                        marker_version = ?,
                        metadata_content_md5 = ?,
                        published_platforms_json = ?,
                        has_metadata_block = ?,
                        content_updated = ?
                    WHERE id = ?
                """, (
                    identity.article_id,
                    identity.current_path,
                    identity.title,
                    identity.content_md5,
                    identity.status,
                    identity.updated_at,
                    self._serialize_tuple(identity.tags),
                    identity.marker_name,
                    identity.marker_version,
                    identity.metadata_content_md5,
                    self._serialize_platforms(identity.published_platforms),
                    1 if identity.has_metadata_block else 0,
                    1 if identity.content_updated else 0,
                    record_id,
                ))
            else:
                cursor = conn.execute("""
                    INSERT INTO articles (
                        article_id, current_path, title, content_md5, status,
                        updated_at, tags_json, marker_name, marker_version,
                        metadata_content_md5, published_platforms_json,
                        has_metadata_block, content_updated, repo_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    identity.article_id,
                    identity.current_path,
                    identity.title,
                    identity.content_md5,
                    identity.status,
                    identity.updated_at,
                    self._serialize_tuple(identity.tags),
                    identity.marker_name,
                    identity.marker_version,
                    identity.metadata_content_md5,
                    self._serialize_platforms(identity.published_platforms),
                    1 if identity.has_metadata_block else 0,
                    1 if identity.content_updated else 0,
                    repo_id,
                ))
                record_id = cursor.lastrowid

            # Update path history
            if identity.article_id:
                self._update_path_history(conn, identity.article_id, identity.current_path, repo_id)

            conn.commit()

            # Return updated record
            return self.get_by_path(identity.current_path)

    def mark_path_deleted(self, path: str) -> ArticleRecord | None:
        """Mark a path as deleted."""
        self._ensure_schema()
        repo_id = self._get_repo_id()

        with self._get_connection() as conn:
            # Get current record
            record = self.get_by_path(path)
            if record is None:
                return None

            # Update article status
            new_status = "missing" if record.article_id else "deleted"
            now = datetime.now(tz=timezone.utc).astimezone().isoformat()

            conn.execute("""
                UPDATE articles SET
                    status = ?,
                    updated_at = ?
                WHERE id = ?
            """, (new_status, now, record.id))

            # Update path history
            if record.article_id:
                conn.execute("""
                    UPDATE article_path_history SET
                        is_current = 0,
                        is_deleted = 1,
                        last_seen_at = datetime('now')
                    WHERE article_id = ? AND path = ? AND repo_id = ?
                """, (record.article_id, path, repo_id))

            conn.commit()

            return self.get_by_id(record.id)

    def get_by_id(self, record_id: int) -> ArticleRecord | None:
        """Get article by internal ID."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM articles WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            return self._row_to_record(row)

    def _update_path_history(
        self,
        conn: sqlite3.Connection,
        article_id: str,
        current_path: str,
        repo_id: str,
    ) -> None:
        """Update path history for an article."""
        # Mark all existing paths as non-current
        conn.execute("""
            UPDATE article_path_history SET
                is_current = 0,
                last_seen_at = datetime('now')
            WHERE article_id = ? AND repo_id = ?
        """, (article_id, repo_id))

        # Insert or update current path
        conn.execute("""
            INSERT INTO article_path_history (article_id, path, is_current, is_deleted, repo_id)
            VALUES (?, ?, 1, 0, ?)
            ON CONFLICT(article_id, path, repo_id) DO UPDATE SET
                is_current = 1,
                is_deleted = 0,
                last_seen_at = datetime('now')
        """, (article_id, current_path, repo_id))

    def _row_to_record(self, row: sqlite3.Row) -> ArticleRecord:
        """Convert database row to ArticleRecord."""
        return ArticleRecord(
            id=row["id"],
            article_id=row["article_id"],
            current_path=row["current_path"],
            title=row["title"],
            content_md5=row["content_md5"],
            status=row["status"],
            updated_at=row["updated_at"],
            tags=self._deserialize_tuple(row["tags_json"]),
            marker_name=row["marker_name"],
            marker_version=row["marker_version"],
            metadata_content_md5=row["metadata_content_md5"],
            published_platforms=self._deserialize_platforms(row["published_platforms_json"]),
            has_metadata_block=bool(row["has_metadata_block"]),
            content_updated=bool(row["content_updated"]),
        )

    @staticmethod
    def _serialize_tuple(data: tuple[Any, ...] | None) -> str | None:
        """Serialize tuple to JSON string."""
        if data is None:
            return None
        import json
        return json.dumps(list(data))

    @staticmethod
    def _deserialize_tuple(data: str | None) -> tuple[Any, ...]:
        """Deserialize JSON string to tuple."""
        if data is None:
            return ()
        import json
        return tuple(json.loads(data))

    @staticmethod
    def _serialize_platforms(data: tuple[Any, ...]) -> str | None:
        """Serialize platforms to JSON string."""
        if not data:
            return None
        import json
        return json.dumps([item.to_dict() for item in data])

    @staticmethod
    def _deserialize_platforms(data: str | None) -> tuple[Any, ...]:
        """Deserialize platforms from JSON string."""
        if not data:
            return ()
        import json
        from src.main.parser.metadata import PublishedPlatformRecord
        return tuple(
            PublishedPlatformRecord.from_dict(item)
            for item in json.loads(data)
        )


class HybridArticleRepository:
    """Hybrid repository that uses in-memory with optional database persistence.

    This repository maintains backward compatibility with existing in-memory
    implementation while allowing optional database persistence for production use.
    """

    def __init__(
        self,
        use_db: bool = False,
        accessor: ArticlesAccessor | None = None,
    ) -> None:
        """Initialize hybrid repository.

        Args:
            use_db: If True, use database persistence; otherwise use in-memory only
            accessor: Optional shared context accessor for database operations
        """
        from src.main.articles.repository import ArticleRepository

        self._memory_repo = ArticleRepository()
        self._use_db = use_db
        self._db_repo: DatabaseArticleRepository | None = (
            DatabaseArticleRepository(accessor) if use_db else None
        )

    @property
    def db_repository(self) -> DatabaseArticleRepository | None:
        """Get the database repository if enabled."""
        return self._db_repo

    def list_articles(self) -> tuple[ArticleRecord, ...]:
        """List all articles."""
        if self._db_repo:
            return self._db_repo.list_articles()
        return self._memory_repo.list_articles()

    def get_by_article_id(self, article_id: str) -> ArticleRecord | None:
        """Get article by article_id."""
        if self._db_repo:
            return self._db_repo.get_by_article_id(article_id)
        return self._memory_repo.get_by_article_id(article_id)

    def get_by_path(self, path: str) -> ArticleRecord | None:
        """Get article by current path."""
        if self._db_repo:
            return self._db_repo.get_by_path(path)
        return self._memory_repo.get_by_path(path)

    def list_paths(self, article_id: str) -> tuple[ArticlePathRecord, ...]:
        """List all path records for an article."""
        if self._db_repo:
            return self._db_repo.list_paths(article_id)
        return self._memory_repo.list_paths(article_id)

    def upsert_identity(self, identity: ArticleIdentity) -> ArticleRecord:
        """Insert or update article from identity."""
        if self._db_repo:
            return self._db_repo.upsert_identity(identity)

        result = self._memory_repo.upsert_identity(identity)
        # Sync to in-memory
        return result

    def mark_path_deleted(self, path: str) -> ArticleRecord | None:
        """Mark a path as deleted."""
        if self._db_repo:
            return self._db_repo.mark_path_deleted(path)
        return self._memory_repo.mark_path_deleted(path)

    def get_by_id(self, record_id: int) -> ArticleRecord | None:
        """Get article by internal ID (memory repo only)."""
        return self._memory_repo.get_by_id(record_id)
