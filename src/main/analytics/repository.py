"""Repository layer for analytics data access.

This module provides database access methods for analytics tables
including platform daily stats, article snapshots, and tag analytics.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

from src.main.analytics.models import (
    ArticleSnapshot,
    PeriodType,
    PlatformDailyStats,
    TagDailyStats,
)
from src.main.common.errors import NotFoundError, UnexpectedError
from src.main.infra.db import SQLiteDatabase


class AnalyticsRepository:
    """Repository for analytics data access."""

    def __init__(self, db: SQLiteDatabase) -> None:
        """Initialize repository with database connection.

        Args:
            db: Database instance for runtime analytics data
        """
        self._db = db

    # Platform Daily Stats Operations

    def upsert_platform_daily(self, stats: PlatformDailyStats) -> None:
        """Insert or update platform daily statistics.

        Args:
            stats: Platform daily statistics to upsert
        """
        self._db.execute(
            """
            INSERT INTO analytics_platform_daily
            (repo_id, stat_date, platform_id, publish_count, read_count,
             like_count, comment_count, favorite_count, share_count,
             follow_count, fans_delta, revenue_amount, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(repo_id, stat_date, platform_id) DO UPDATE SET
                publish_count = excluded.publish_count,
                read_count = excluded.read_count,
                like_count = excluded.like_count,
                comment_count = excluded.comment_count,
                favorite_count = excluded.favorite_count,
                share_count = excluded.share_count,
                follow_count = excluded.follow_count,
                fans_delta = excluded.fans_delta,
                revenue_amount = excluded.revenue_amount,
                updated_at = excluded.updated_at
            """,
            (
                stats.repo_id,
                stats.stat_date.isoformat(),
                stats.platform_id,
                stats.publish_count,
                stats.read_count,
                stats.like_count,
                stats.comment_count,
                stats.favorite_count,
                stats.share_count,
                stats.follow_count,
                stats.fans_delta,
                stats.revenue_amount,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
            ),
        )

    def get_platform_daily(
        self, repo_id: str, stat_date: date, platform_id: str
    ) -> PlatformDailyStats | None:
        """Get platform daily statistics for a specific date and platform.

        Args:
            repo_id: Repository ID
            stat_date: Statistics date
            platform_id: Platform ID

        Returns:
            Platform daily statistics or None if not found
        """
        row = self._db.fetch_one(
            """
            SELECT repo_id, stat_date, platform_id,
                   publish_count, read_count, like_count, comment_count,
                   favorite_count, share_count, follow_count, fans_delta,
                   revenue_amount
            FROM analytics_platform_daily
            WHERE repo_id = ? AND stat_date = ? AND platform_id = ?
            """,
            (repo_id, stat_date.isoformat(), platform_id),
        )

        if not row:
            return None

        return PlatformDailyStats(
            repo_id=row["repo_id"],
            stat_date=date.fromisoformat(row["stat_date"]),
            platform_id=row["platform_id"],
            publish_count=row["publish_count"],
            read_count=row["read_count"],
            like_count=row["like_count"],
            comment_count=row["comment_count"],
            favorite_count=row["favorite_count"],
            share_count=row["share_count"],
            follow_count=row["follow_count"],
            fans_delta=row["fans_delta"],
            revenue_amount=row["revenue_amount"],
        )

    def get_platform_daily_range(
        self, repo_id: str, start_date: date, end_date: date, platform_id: str | None = None
    ) -> list[PlatformDailyStats]:
        """Get platform daily statistics for a date range.

        Args:
            repo_id: Repository ID
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            platform_id: Optional platform ID filter

        Returns:
            List of platform daily statistics
        """
        sql = """
            SELECT repo_id, stat_date, platform_id,
                   publish_count, read_count, like_count, comment_count,
                   favorite_count, share_count, follow_count, fans_delta,
                   revenue_amount
            FROM analytics_platform_daily
            WHERE repo_id = ? AND stat_date BETWEEN ? AND ?
        """
        params = [repo_id, start_date.isoformat(), end_date.isoformat()]

        if platform_id:
            sql += " AND platform_id = ?"
            params.append(platform_id)

        sql += " ORDER BY stat_date ASC, platform_id ASC"

        rows = self._db.fetch_all(sql, tuple(params))

        return [
            PlatformDailyStats(
                repo_id=row["repo_id"],
                stat_date=date.fromisoformat(row["stat_date"]),
                platform_id=row["platform_id"],
                publish_count=row["publish_count"],
                read_count=row["read_count"],
                like_count=row["like_count"],
                comment_count=row["comment_count"],
                favorite_count=row["favorite_count"],
                share_count=row["share_count"],
                follow_count=row["follow_count"],
                fans_delta=row["fans_delta"],
                revenue_amount=row["revenue_amount"],
            )
            for row in rows
        ]

    # Article Snapshot Operations

    def upsert_article_snapshot(self, snapshot: ArticleSnapshot) -> None:
        """Insert or update article performance snapshot.

        Args:
            snapshot: Article snapshot to upsert
        """
        self._db.execute(
            """
            INSERT INTO analytics_article_snapshots
            (snapshot_id, repo_id, article_id, article_title_snapshot,
             platform_id, record_id, snapshot_date, read_count, like_count,
             comment_count, share_count, favorite_count, revenue_amount,
             created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(snapshot_id) DO UPDATE SET
                read_count = excluded.read_count,
                like_count = excluded.like_count,
                comment_count = excluded.comment_count,
                share_count = excluded.share_count,
                favorite_count = excluded.favorite_count,
                revenue_amount = excluded.revenue_amount,
                updated_at = excluded.updated_at
            """,
            (
                f"{snapshot.article_id}_{snapshot.platform_id}_{snapshot.snapshot_date.isoformat()}",
                snapshot.repo_id,
                snapshot.article_id,
                snapshot.article_title,
                snapshot.platform_id,
                snapshot.record_id,
                snapshot.snapshot_date.isoformat(),
                snapshot.read_count,
                snapshot.like_count,
                snapshot.comment_count,
                snapshot.share_count,
                snapshot.favorite_count,
                snapshot.revenue_amount,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
            ),
        )

    def get_article_snapshots(
        self,
        repo_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
        platform_id: str | None = None,
        limit: int = 100,
    ) -> list[ArticleSnapshot]:
        """Get article snapshots with optional filtering.

        Args:
            repo_id: Repository ID
            start_date: Optional start date filter
            end_date: Optional end date filter
            platform_id: Optional platform ID filter
            limit: Maximum number of snapshots to return

        Returns:
            List of article snapshots
        """
        sql = """
            SELECT snapshot_id, repo_id, article_id, article_title_snapshot,
                   platform_id, record_id, snapshot_date, read_count,
                   like_count, comment_count, share_count, favorite_count,
                   revenue_amount
            FROM analytics_article_snapshots
            WHERE repo_id = ?
        """
        params = [repo_id]

        if start_date:
            sql += " AND snapshot_date >= ?"
            params.append(start_date.isoformat())

        if end_date:
            sql += " AND snapshot_date <= ?"
            params.append(end_date.isoformat())

        if platform_id:
            sql += " AND platform_id = ?"
            params.append(platform_id)

        sql += " ORDER BY snapshot_date DESC LIMIT ?"
        params.append(limit)

        rows = self._db.fetch_all(sql, tuple(params))

        return [
            ArticleSnapshot(
                repo_id=row["repo_id"],
                article_id=row["article_id"],
                article_title=row["article_title_snapshot"],
                platform_id=row["platform_id"],
                record_id=row["record_id"],
                snapshot_date=date.fromisoformat(row["snapshot_date"]),
                read_count=row["read_count"],
                like_count=row["like_count"],
                comment_count=row["comment_count"],
                share_count=row["share_count"],
                favorite_count=row["favorite_count"],
                revenue_amount=row["revenue_amount"],
            )
            for row in rows
        ]

    # Tag Daily Stats Operations

    def upsert_tag_daily(self, stats: TagDailyStats) -> None:
        """Insert or update tag daily statistics.

        Args:
            stats: Tag daily statistics to upsert
        """
        self._db.execute(
            """
            INSERT INTO analytics_tag_daily
            (repo_id, stat_date, platform_id, tag_name, article_count,
             read_count, engagement_count, revenue_amount, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(repo_id, stat_date, platform_id, tag_name) DO UPDATE SET
                article_count = excluded.article_count,
                read_count = excluded.read_count,
                engagement_count = excluded.engagement_count,
                revenue_amount = excluded.revenue_amount,
                updated_at = excluded.updated_at
            """,
            (
                stats.repo_id,
                stats.stat_date.isoformat(),
                stats.platform_id,
                stats.tag_name,
                stats.article_count,
                stats.read_count,
                stats.engagement_count,
                stats.revenue_amount,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
            ),
        )

    def get_tag_daily_range(
        self,
        repo_id: str,
        start_date: date,
        end_date: date,
        platform_id: str | None = None,
        tag_name: str | None = None,
    ) -> list[TagDailyStats]:
        """Get tag daily statistics for a date range.

        Args:
            repo_id: Repository ID
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            platform_id: Optional platform ID filter
            tag_name: Optional tag name filter

        Returns:
            List of tag daily statistics
        """
        sql = """
            SELECT repo_id, stat_date, platform_id, tag_name,
                   article_count, read_count, engagement_count, revenue_amount
            FROM analytics_tag_daily
            WHERE repo_id = ? AND stat_date BETWEEN ? AND ?
        """
        params = [repo_id, start_date.isoformat(), end_date.isoformat()]

        if platform_id:
            sql += " AND platform_id = ?"
            params.append(platform_id)

        if tag_name:
            sql += " AND tag_name = ?"
            params.append(tag_name)

        sql += " ORDER BY stat_date ASC, platform_id ASC, tag_name ASC"

        rows = self._db.fetch_all(sql, tuple(params))

        return [
            TagDailyStats(
                repo_id=row["repo_id"],
                stat_date=date.fromisoformat(row["stat_date"]),
                platform_id=row["platform_id"],
                tag_name=row["tag_name"],
                article_count=row["article_count"],
                read_count=row["read_count"],
                engagement_count=row["engagement_count"],
                revenue_amount=row["revenue_amount"],
            )
            for row in rows
        ]

    # Aggregation Query Helpers

    def get_total_reads_by_platform(
        self, repo_id: str, start_date: date, end_date: date
    ) -> dict[str, int]:
        """Get total read counts grouped by platform.

        Args:
            repo_id: Repository ID
            start_date: Start date
            end_date: End date

        Returns:
            Dictionary mapping platform_id to total read count
        """
        rows = self._db.fetch_all(
            """
            SELECT platform_id, SUM(read_count) as total_reads
            FROM analytics_platform_daily
            WHERE repo_id = ? AND stat_date BETWEEN ? AND ?
            GROUP BY platform_id
            """,
            (repo_id, start_date.isoformat(), end_date.isoformat()),
        )

        return {row["platform_id"]: row["total_reads"] for row in rows}

    def get_total_publishes_by_platform(
        self, repo_id: str, start_date: date, end_date: date
    ) -> dict[str, int]:
        """Get total publish counts grouped by platform.

        Args:
            repo_id: Repository ID
            start_date: Start date
            end_date: End date

        Returns:
            Dictionary mapping platform_id to total publish count
        """
        rows = self._db.fetch_all(
            """
            SELECT platform_id, SUM(publish_count) as total_publishes
            FROM analytics_platform_daily
            WHERE repo_id = ? AND stat_date BETWEEN ? AND ?
            GROUP BY platform_id
            """,
            (repo_id, start_date.isoformat(), end_date.isoformat()),
        )

        return {row["platform_id"]: row["total_publishes"] for row in rows}
