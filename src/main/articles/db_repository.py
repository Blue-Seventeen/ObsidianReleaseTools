"""Persistent article repository using the active repository runtime.db."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.main.articles.models import ArticleIdentity, ArticlePathRecord, ArticleRecord
from src.main.parser.metadata import (
    DEFAULT_MARKER_VERSION,
    DEFAULT_METADATA_MARKER,
    PublishedPlatformRecord,
)
from src.main.repo_context.accessor import ArticlesAccessor


UNTRACKED_ARTICLE_PREFIX = "__untracked__:"


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).astimezone().isoformat()


def _md5_text(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


class DatabaseArticleRepository:
    """Database-backed article repository aligned to runtime_db_schema.sql."""

    def __init__(self, accessor: ArticlesAccessor | None = None, lazy_init: bool = True) -> None:
        self.accessor = accessor or ArticlesAccessor()
        self._schema_initialized = False
        if not lazy_init:
            self._init_schema()
            self._schema_initialized = True

    def _ensure_schema(self) -> None:
        if self._schema_initialized:
            return
        self._init_schema()
        self._schema_initialized = True

    def _get_context(self):
        return self.accessor._get_context()

    def _get_repo_id(self) -> str:
        return self._get_context().repo_id

    def _get_db_path(self) -> str:
        return self.accessor.get_runtime_db_path()

    def _get_connection(self) -> sqlite3.Connection:
        db_path = self._get_db_path()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._get_connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS repository_profile (
                    repo_id TEXT PRIMARY KEY,
                    repo_name TEXT NOT NULL,
                    repo_root TEXT NOT NULL,
                    attachment_root TEXT,
                    repo_fingerprint TEXT NOT NULL UNIQUE,
                    default_branch TEXT,
                    default_locale TEXT,
                    default_timezone TEXT,
                    status TEXT NOT NULL DEFAULT 'active',
                    last_scan_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS articles (
                    article_id TEXT PRIMARY KEY,
                    repo_id TEXT NOT NULL,
                    current_path TEXT NOT NULL,
                    directory_path TEXT NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT,
                    content_md5 TEXT NOT NULL,
                    metadata_md5 TEXT,
                    status TEXT NOT NULL,
                    word_count INTEGER,
                    size_bytes INTEGER,
                    source_type TEXT NOT NULL DEFAULT 'markdown',
                    visibility_type TEXT NOT NULL DEFAULT 'public',
                    is_content_latest INTEGER NOT NULL DEFAULT 1,
                    last_modified_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    deleted_at TEXT,
                    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS article_paths (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id TEXT NOT NULL,
                    path TEXT NOT NULL,
                    is_current INTEGER NOT NULL DEFAULT 0,
                    is_deleted INTEGER NOT NULL DEFAULT 0,
                    recorded_at TEXT NOT NULL,
                    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS article_tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id TEXT NOT NULL,
                    tag_name TEXT NOT NULL,
                    tag_source TEXT NOT NULL DEFAULT 'metadata',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE
                );

                CREATE UNIQUE INDEX IF NOT EXISTS idx_articles_repo_path ON articles(repo_id, current_path);
                CREATE INDEX IF NOT EXISTS idx_articles_status ON articles(repo_id, status, updated_at);
                CREATE INDEX IF NOT EXISTS idx_article_paths_article ON article_paths(article_id);
                CREATE INDEX IF NOT EXISTS idx_article_paths_current ON article_paths(article_id, is_current);
                CREATE UNIQUE INDEX IF NOT EXISTS idx_article_paths_unique ON article_paths(article_id, path);
                CREATE UNIQUE INDEX IF NOT EXISTS idx_article_tags_unique ON article_tags(article_id, tag_name);
                CREATE INDEX IF NOT EXISTS idx_article_tags_name ON article_tags(tag_name);
                """
            )
            self._ensure_extra_columns(conn)
            self._ensure_repo_profile(conn)
            conn.commit()

    def _ensure_extra_columns(self, conn: sqlite3.Connection) -> None:
        existing_columns = {
            str(row["name"])
            for row in conn.execute("PRAGMA table_info(articles)").fetchall()
        }
        desired_columns = {
            "marker_name": "TEXT",
            "marker_version": "INTEGER",
            "metadata_content_md5": "TEXT",
            "published_platforms_json": "TEXT",
            "has_metadata_block": "INTEGER NOT NULL DEFAULT 0",
            "content_updated": "INTEGER NOT NULL DEFAULT 0",
        }
        for column_name, column_sql in desired_columns.items():
            if column_name not in existing_columns:
                conn.execute(f"ALTER TABLE articles ADD COLUMN {column_name} {column_sql}")

    def _ensure_repo_profile(self, conn: sqlite3.Connection) -> None:
        context = self._get_context()
        existing = conn.execute(
            "SELECT repo_id FROM repository_profile WHERE repo_id = ?",
            (context.repo_id,),
        ).fetchone()
        if existing is not None:
            return
        now = _now_iso()
        repo_root = str(context.repo_root or "")
        repo_name = Path(repo_root).name or context.repo_id
        repo_fingerprint = str(context.repo_fingerprint or _md5_text(f"{context.repo_id}:{repo_root}"))
        conn.execute(
            """
            INSERT INTO repository_profile (
                repo_id, repo_name, repo_root, attachment_root, repo_fingerprint,
                default_branch, default_locale, default_timezone, status,
                last_scan_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                context.repo_id,
                repo_name,
                repo_root,
                str(context.attachment_root or repo_root),
                repo_fingerprint,
                "main",
                str(context.default_locale or "zh-CN"),
                str(context.default_timezone or "Asia/Shanghai"),
                "active",
                now,
                now,
                now,
            ),
        )

    def list_articles(self) -> tuple[ArticleRecord, ...]:
        self._ensure_schema()
        repo_id = self._get_repo_id()
        with self._get_connection() as conn:
            self._ensure_repo_profile(conn)
            cursor = conn.execute(
                """
                SELECT rowid AS internal_id, * FROM articles
                WHERE repo_id = ?
                ORDER BY current_path, internal_id
                """,
                (repo_id,),
            )
            return tuple(self._row_to_record(row, conn=conn) for row in cursor.fetchall())

    def get_by_article_id(self, article_id: str) -> ArticleRecord | None:
        self._ensure_schema()
        repo_id = self._get_repo_id()
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT rowid AS internal_id, * FROM articles
                WHERE article_id = ? AND repo_id = ?
                """,
                (article_id, repo_id),
            ).fetchone()
            return None if row is None else self._row_to_record(row, conn=conn)

    def get_by_path(self, path: str) -> ArticleRecord | None:
        self._ensure_schema()
        repo_id = self._get_repo_id()
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT rowid AS internal_id, * FROM articles
                WHERE current_path = ? AND repo_id = ?
                """,
                (path, repo_id),
            ).fetchone()
            return None if row is None else self._row_to_record(row, conn=conn)

    def get_storage_article_id_by_path(self, path: str) -> str | None:
        """Return the actual DB article_id for a path, including synthetic IDs."""

        self._ensure_schema()
        repo_id = self._get_repo_id()
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT article_id FROM articles
                WHERE current_path = ? AND repo_id = ?
                """,
                (path, repo_id),
            ).fetchone()
        return None if row is None else str(row["article_id"])

    def list_paths(self, article_id: str) -> tuple[ArticlePathRecord, ...]:
        self._ensure_schema()
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT article_id, path, is_current, is_deleted FROM article_paths
                WHERE article_id = ?
                ORDER BY path
                """,
                (article_id,),
            )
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
        self._ensure_schema()
        repo_id = self._get_repo_id()
        db_article_id = self._db_article_id(identity, repo_id)
        now = _now_iso()

        with self._get_connection() as conn:
            self._ensure_repo_profile(conn)
            existing = self._resolve_existing_row(conn, identity, repo_id, db_article_id)
            previous_db_article_id = str(existing["article_id"]) if existing else None
            created_at = str(existing["created_at"]) if existing and existing["created_at"] else now

            if existing and previous_db_article_id != db_article_id:
                # Replace synthetic untracked rows with the real metadata
                # article id. Dependent rows are rebuilt below.
                conn.execute(
                    "DELETE FROM articles WHERE article_id = ? AND repo_id = ?",
                    (previous_db_article_id, repo_id),
                )

            conn.execute(
                """
                INSERT INTO articles (
                    article_id, repo_id, current_path, directory_path, title, summary,
                    content_md5, metadata_md5, status, word_count, size_bytes,
                    source_type, visibility_type, is_content_latest, last_modified_at,
                    created_at, updated_at, deleted_at, marker_name, marker_version,
                    metadata_content_md5, published_platforms_json, has_metadata_block,
                    content_updated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(article_id) DO UPDATE SET
                    repo_id = excluded.repo_id,
                    current_path = excluded.current_path,
                    directory_path = excluded.directory_path,
                    title = excluded.title,
                    summary = excluded.summary,
                    content_md5 = excluded.content_md5,
                    metadata_md5 = excluded.metadata_md5,
                    status = excluded.status,
                    word_count = excluded.word_count,
                    size_bytes = excluded.size_bytes,
                    source_type = excluded.source_type,
                    visibility_type = excluded.visibility_type,
                    is_content_latest = excluded.is_content_latest,
                    last_modified_at = excluded.last_modified_at,
                    updated_at = excluded.updated_at,
                    deleted_at = excluded.deleted_at,
                    marker_name = excluded.marker_name,
                    marker_version = excluded.marker_version,
                    metadata_content_md5 = excluded.metadata_content_md5,
                    published_platforms_json = excluded.published_platforms_json,
                    has_metadata_block = excluded.has_metadata_block,
                    content_updated = excluded.content_updated
                """,
                (
                    db_article_id,
                    repo_id,
                    identity.current_path,
                    self._directory_path(identity.current_path),
                    identity.title,
                    None,
                    identity.content_md5,
                    identity.metadata_content_md5,
                    identity.status,
                    None,
                    self._size_bytes(identity.current_path),
                    "markdown",
                    "public",
                    0 if identity.content_updated else 1,
                    identity.updated_at,
                    created_at,
                    identity.updated_at or now,
                    None,
                    identity.marker_name,
                    int(identity.marker_version or DEFAULT_MARKER_VERSION),
                    identity.metadata_content_md5,
                    self._serialize_platforms(identity.published_platforms),
                    1 if identity.has_metadata_block else 0,
                    1 if identity.content_updated else 0,
                ),
            )
            self._replace_tags(conn, db_article_id, identity.tags)
            self._update_path_history(conn, db_article_id, identity.current_path)
            conn.commit()

        record = self.get_by_path(identity.current_path)
        if record is None:
            raise RuntimeError(f"failed to persist article: {identity.current_path}")
        return record

    def mark_path_deleted(self, path: str) -> ArticleRecord | None:
        self._ensure_schema()
        repo_id = self._get_repo_id()
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT rowid AS internal_id, * FROM articles WHERE current_path = ? AND repo_id = ?",
                (path, repo_id),
            ).fetchone()
            if row is None:
                return None
            status = "missing" if not self._is_untracked_id(str(row["article_id"])) else "deleted"
            now = _now_iso()
            conn.execute(
                """
                UPDATE articles
                SET status = ?, updated_at = ?, deleted_at = ?
                WHERE article_id = ? AND repo_id = ?
                """,
                (status, now, now, row["article_id"], repo_id),
            )
            conn.execute(
                """
                UPDATE article_paths
                SET is_current = 0, is_deleted = 1, recorded_at = ?
                WHERE article_id = ? AND path = ?
                """,
                (now, row["article_id"], path),
            )
            conn.commit()
            return self.get_by_id(int(row["internal_id"]))

    def get_by_id(self, record_id: int) -> ArticleRecord | None:
        self._ensure_schema()
        repo_id = self._get_repo_id()
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT rowid AS internal_id, * FROM articles WHERE rowid = ? AND repo_id = ?",
                (record_id, repo_id),
            ).fetchone()
            return None if row is None else self._row_to_record(row, conn=conn)

    def _resolve_existing_row(
        self,
        conn: sqlite3.Connection,
        identity: ArticleIdentity,
        repo_id: str,
        db_article_id: str,
    ) -> sqlite3.Row | None:
        if identity.article_id:
            row = conn.execute(
                "SELECT rowid AS internal_id, * FROM articles WHERE article_id = ? AND repo_id = ?",
                (identity.article_id, repo_id),
            ).fetchone()
            if row is not None:
                return row
        row = conn.execute(
            "SELECT rowid AS internal_id, * FROM articles WHERE current_path = ? AND repo_id = ?",
            (identity.current_path, repo_id),
        ).fetchone()
        if row is not None:
            return row
        return conn.execute(
            "SELECT rowid AS internal_id, * FROM articles WHERE article_id = ? AND repo_id = ?",
            (db_article_id, repo_id),
        ).fetchone()

    def _replace_tags(
        self,
        conn: sqlite3.Connection,
        db_article_id: str,
        tags: tuple[str, ...],
    ) -> None:
        conn.execute("DELETE FROM article_tags WHERE article_id = ?", (db_article_id,))
        now = _now_iso()
        for tag in tags:
            tag_name = str(tag or "").strip()
            if not tag_name:
                continue
            conn.execute(
                """
                INSERT OR IGNORE INTO article_tags (article_id, tag_name, tag_source, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (db_article_id, tag_name, "metadata", now),
            )

    def _update_path_history(
        self,
        conn: sqlite3.Connection,
        db_article_id: str,
        current_path: str,
    ) -> None:
        now = _now_iso()
        conn.execute(
            """
            UPDATE article_paths
            SET is_current = 0
            WHERE article_id = ?
            """,
            (db_article_id,),
        )
        conn.execute(
            """
            INSERT INTO article_paths (article_id, path, is_current, is_deleted, recorded_at)
            VALUES (?, ?, 1, 0, ?)
            ON CONFLICT DO NOTHING
            """,
            (db_article_id, current_path, now),
        )
        conn.execute(
            """
            UPDATE article_paths
            SET is_current = 1, is_deleted = 0, recorded_at = ?
            WHERE article_id = ? AND path = ?
            """,
            (now, db_article_id, current_path),
        )

    def _row_to_record(self, row: sqlite3.Row, *, conn: sqlite3.Connection) -> ArticleRecord:
        raw_article_id = str(row["article_id"])
        public_article_id = None if self._is_untracked_id(raw_article_id) else raw_article_id
        marker_name = self._row_get(row, "marker_name") or DEFAULT_METADATA_MARKER
        marker_version = self._row_get(row, "marker_version") or DEFAULT_MARKER_VERSION
        metadata_content_md5 = self._row_get(row, "metadata_content_md5") or self._row_get(row, "metadata_md5")
        content_updated = bool(self._row_get(row, "content_updated") or False)
        has_metadata_block = bool(self._row_get(row, "has_metadata_block") or False)
        return ArticleRecord(
            id=int(row["internal_id"]),
            article_id=public_article_id,
            current_path=row["current_path"],
            title=row["title"],
            content_md5=row["content_md5"],
            status=row["status"],
            updated_at=row["updated_at"],
            tags=self._load_tags(conn, raw_article_id),
            marker_name=str(marker_name),
            marker_version=int(marker_version),
            metadata_content_md5=metadata_content_md5,
            published_platforms=self._deserialize_platforms(self._row_get(row, "published_platforms_json")),
            has_metadata_block=has_metadata_block,
            content_updated=content_updated,
        )

    def _load_tags(self, conn: sqlite3.Connection, db_article_id: str) -> tuple[str, ...]:
        rows = conn.execute(
            "SELECT tag_name FROM article_tags WHERE article_id = ? ORDER BY tag_name",
            (db_article_id,),
        ).fetchall()
        return tuple(str(row["tag_name"]) for row in rows)

    def _db_article_id(self, identity: ArticleIdentity, repo_id: str) -> str:
        if identity.article_id:
            return identity.article_id
        return f"{UNTRACKED_ARTICLE_PREFIX}{_md5_text(f'{repo_id}:{identity.current_path}')}"

    @staticmethod
    def _is_untracked_id(article_id: str) -> bool:
        return article_id.startswith(UNTRACKED_ARTICLE_PREFIX)

    def _size_bytes(self, relative_path: str) -> int | None:
        try:
            path = Path(self._get_context().repo_root) / relative_path
            return path.stat().st_size if path.exists() else None
        except Exception:
            return None

    @staticmethod
    def _directory_path(current_path: str) -> str:
        parent = Path(current_path).parent.as_posix()
        return "" if parent == "." else parent

    @staticmethod
    def _row_get(row: sqlite3.Row, key: str) -> Any:
        return row[key] if key in row.keys() else None

    @staticmethod
    def _serialize_platforms(data: tuple[Any, ...]) -> str | None:
        if not data:
            return None
        return json.dumps([item.to_dict() for item in data], ensure_ascii=False)

    @staticmethod
    def _deserialize_platforms(data: str | None) -> tuple[PublishedPlatformRecord, ...]:
        if not data:
            return ()
        return tuple(PublishedPlatformRecord.from_dict(item) for item in json.loads(data))


class HybridArticleRepository:
    """Compatibility wrapper that can use memory or runtime.db storage."""

    def __init__(
        self,
        use_db: bool = False,
        accessor: ArticlesAccessor | None = None,
    ) -> None:
        from src.main.articles.repository import ArticleRepository

        self._memory_repo = ArticleRepository()
        self._db_repo: DatabaseArticleRepository | None = (
            DatabaseArticleRepository(accessor) if use_db else None
        )

    @property
    def db_repository(self) -> DatabaseArticleRepository | None:
        return self._db_repo

    def list_articles(self) -> tuple[ArticleRecord, ...]:
        return self._db_repo.list_articles() if self._db_repo else self._memory_repo.list_articles()

    def get_by_article_id(self, article_id: str) -> ArticleRecord | None:
        return self._db_repo.get_by_article_id(article_id) if self._db_repo else self._memory_repo.get_by_article_id(article_id)

    def get_by_path(self, path: str) -> ArticleRecord | None:
        return self._db_repo.get_by_path(path) if self._db_repo else self._memory_repo.get_by_path(path)

    def get_storage_article_id_by_path(self, path: str) -> str | None:
        if self._db_repo:
            return self._db_repo.get_storage_article_id_by_path(path)
        record = self._memory_repo.get_by_path(path)
        return None if record is None else record.article_id

    def list_paths(self, article_id: str) -> tuple[ArticlePathRecord, ...]:
        return self._db_repo.list_paths(article_id) if self._db_repo else self._memory_repo.list_paths(article_id)

    def upsert_identity(self, identity: ArticleIdentity) -> ArticleRecord:
        return self._db_repo.upsert_identity(identity) if self._db_repo else self._memory_repo.upsert_identity(identity)

    def mark_path_deleted(self, path: str) -> ArticleRecord | None:
        return self._db_repo.mark_path_deleted(path) if self._db_repo else self._memory_repo.mark_path_deleted(path)

    def get_by_id(self, record_id: int) -> ArticleRecord | None:
        return self._db_repo.get_by_id(record_id) if self._db_repo else self._memory_repo.get_by_id(record_id)
