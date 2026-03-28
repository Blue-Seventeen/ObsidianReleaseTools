from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

from src.main.articles.models import ArticleIdentity, ArticlePathRecord, ArticleRecord


class ArticleRepository:
    """In-memory repository used by WS03 services and tests."""

    def __init__(self) -> None:
        self._next_id = 1
        self._records: dict[int, ArticleRecord] = {}
        self._article_id_index: dict[str, int] = {}
        self._path_index: dict[str, int] = {}
        self._path_history: dict[str, dict[str, ArticlePathRecord]] = {}

    def list_articles(self) -> tuple[ArticleRecord, ...]:
        articles = sorted(self._records.values(), key=lambda item: (item.current_path, item.id))
        return tuple(articles)

    def get_by_article_id(self, article_id: str) -> ArticleRecord | None:
        record_id = self._article_id_index.get(article_id)
        if record_id is None:
            return None
        return self._records.get(record_id)

    def get_by_path(self, path: str) -> ArticleRecord | None:
        record_id = self._path_index.get(path)
        if record_id is None:
            return None
        return self._records.get(record_id)

    def list_paths(self, article_id: str) -> tuple[ArticlePathRecord, ...]:
        path_records = self._path_history.get(article_id, {})
        return tuple(sorted(path_records.values(), key=lambda item: item.path))

    def upsert_identity(self, identity: ArticleIdentity) -> ArticleRecord:
        existing = self._resolve_existing_record(identity)
        record_id = self._allocate_id() if existing is None else existing.id
        previous_path = None if existing is None else existing.current_path
        previous_article_id = None if existing is None else existing.article_id

        record = ArticleRecord(
            id=record_id,
            article_id=identity.article_id,
            current_path=identity.current_path,
            title=identity.title,
            content_md5=identity.content_md5,
            status=identity.status,
            updated_at=identity.updated_at,
            tags=identity.tags,
            marker_name=identity.marker_name,
            marker_version=identity.marker_version,
            metadata_content_md5=identity.metadata_content_md5,
            published_platforms=identity.published_platforms,
            has_metadata_block=identity.has_metadata_block,
            content_updated=identity.content_updated,
        )

        self._records[record.id] = record

        if previous_path and previous_path != identity.current_path:
            if self._path_index.get(previous_path) == record.id:
                self._path_index.pop(previous_path, None)

        if previous_article_id and previous_article_id != identity.article_id:
            self._article_id_index.pop(previous_article_id, None)

        self._path_index[identity.current_path] = record.id

        if identity.article_id is not None:
            self._article_id_index[identity.article_id] = record.id
            self._update_path_history(identity.article_id, identity.current_path, previous_path)

        return record

    def mark_path_deleted(self, path: str) -> ArticleRecord | None:
        record = self.get_by_path(path)
        if record is None:
            return None

        self._path_index.pop(path, None)

        if record.article_id is not None:
            path_records = self._path_history.setdefault(record.article_id, {})
            current = path_records.get(path)
            if current is None:
                current = ArticlePathRecord(article_id=record.article_id, path=path)
                path_records[path] = current
            current.is_current = False
            current.is_deleted = True

        updated = replace(
            record,
            status="missing" if record.article_id else "deleted",
            updated_at=datetime.now(tz=timezone.utc).astimezone().isoformat(),
        )
        self._records[record.id] = updated
        return updated

    def _resolve_existing_record(self, identity: ArticleIdentity) -> ArticleRecord | None:
        if identity.article_id is not None:
            existing = self.get_by_article_id(identity.article_id)
            if existing is not None:
                return existing

        return self.get_by_path(identity.current_path)

    def _update_path_history(
        self,
        article_id: str,
        current_path: str,
        previous_path: str | None,
    ) -> None:
        path_records = self._path_history.setdefault(article_id, {})

        for record in path_records.values():
            record.is_current = False

        if previous_path and previous_path != current_path:
            previous = path_records.get(previous_path)
            if previous is None:
                previous = ArticlePathRecord(article_id=article_id, path=previous_path)
                path_records[previous_path] = previous
            previous.is_current = False
            previous.is_deleted = True

        current = path_records.get(current_path)
        if current is None:
            current = ArticlePathRecord(article_id=article_id, path=current_path)
            path_records[current_path] = current
        current.is_current = True
        current.is_deleted = False

    def _allocate_id(self) -> int:
        next_id = self._next_id
        self._next_id += 1
        return next_id
