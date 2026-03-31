"""Unit tests for analytics repository."""

from __future__ import annotations

import pytest
from datetime import date
from pathlib import Path

from src.main.analytics.models import PlatformDailyStats
from src.main.analytics.repository import AnalyticsRepository
from src.main.infra.db import SQLiteDatabase


@pytest.fixture
def temp_db(tmp_path: Path) -> SQLiteDatabase:
    """Create a temporary database with analytics schema.

    Args:
        tmp_path: Temporary path fixture

    Returns:
        Database instance with schema initialized
    """
    db_path = tmp_path / "test_runtime.db"

    # Create schema
    schema_sql = """
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS schema_meta (
        schema_name TEXT PRIMARY KEY,
        schema_version INTEGER NOT NULL,
        app_version TEXT NOT NULL,
        applied_at TEXT NOT NULL,
        notes TEXT
    );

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

    CREATE TABLE IF NOT EXISTS analytics_platform_daily (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        repo_id TEXT NOT NULL,
        stat_date TEXT NOT NULL,
        platform_id TEXT NOT NULL,
        publish_count INTEGER NOT NULL DEFAULT 0,
        read_count INTEGER NOT NULL DEFAULT 0,
        like_count INTEGER NOT NULL DEFAULT 0,
        comment_count INTEGER NOT NULL DEFAULT 0,
        favorite_count INTEGER NOT NULL DEFAULT 0,
        share_count INTEGER NOT NULL DEFAULT 0,
        follow_count INTEGER NOT NULL DEFAULT 0,
        fans_delta INTEGER NOT NULL DEFAULT 0,
        revenue_amount REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
    );

    CREATE UNIQUE INDEX IF NOT EXISTS idx_analytics_platform_daily_unique
    ON analytics_platform_daily(repo_id, stat_date, platform_id);

    CREATE TABLE IF NOT EXISTS analytics_article_snapshots (
        snapshot_id TEXT PRIMARY KEY,
        repo_id TEXT NOT NULL,
        article_id TEXT NOT NULL,
        article_title_snapshot TEXT NOT NULL,
        platform_id TEXT NOT NULL,
        record_id TEXT,
        snapshot_date TEXT NOT NULL,
        read_count INTEGER NOT NULL DEFAULT 0,
        like_count INTEGER NOT NULL DEFAULT 0,
        comment_count INTEGER NOT NULL DEFAULT 0,
        share_count INTEGER NOT NULL DEFAULT 0,
        favorite_count INTEGER NOT NULL DEFAULT 0,
        revenue_amount REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS analytics_tag_daily (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        repo_id TEXT NOT NULL,
        stat_date TEXT NOT NULL,
        platform_id TEXT NOT NULL,
        tag_name TEXT NOT NULL,
        article_count INTEGER NOT NULL DEFAULT 0,
        read_count INTEGER NOT NULL DEFAULT 0,
        engagement_count INTEGER NOT NULL DEFAULT 0,
        revenue_amount REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
    );

    CREATE UNIQUE INDEX IF NOT EXISTS idx_analytics_tag_daily_unique
    ON analytics_tag_daily(repo_id, stat_date, platform_id, tag_name);

    -- Insert test repository
    INSERT INTO repository_profile (repo_id, repo_name, repo_root, repo_fingerprint, created_at, updated_at)
    VALUES ('test_repo', 'Test Repo', '/test/path', 'test_fp_123', datetime('now'), datetime('now'));

    INSERT OR IGNORE INTO schema_meta (schema_name, schema_version, app_version, applied_at, notes)
    VALUES ('runtime', 1, '0.1.0', datetime('now'), 'Test schema');
    """

    db = SQLiteDatabase(db_path)
    db.initialize(schema_sql)
    return db


@pytest.fixture
def repository(temp_db: SQLiteDatabase) -> AnalyticsRepository:
    """Create analytics repository fixture.

    Args:
        temp_db: Temporary database fixture

    Returns:
        AnalyticsRepository instance
    """
    return AnalyticsRepository(temp_db)


class TestAnalyticsRepository:
    """Tests for AnalyticsRepository."""

    def test_upsert_platform_daily(self, repository: AnalyticsRepository) -> None:
        """Test upserting platform daily statistics."""
        stats = PlatformDailyStats(
            repo_id="test_repo",
            stat_date=date(2026, 3, 29),
            platform_id="wechat",
            publish_count=5,
            read_count=10000,
            like_count=500,
            comment_count=100,
            favorite_count=200,
            share_count=50,
            follow_count=30,
            fans_delta=150,
            revenue_amount=100.0,
        )

        repository.upsert_platform_daily(stats)

        # Verify retrieval
        retrieved = repository.get_platform_daily(
            "test_repo", date(2026, 3, 29), "wechat"
        )

        assert retrieved is not None
        assert retrieved.repo_id == "test_repo"
        assert retrieved.platform_id == "wechat"
        assert retrieved.read_count == 10000

    def test_upsert_platform_daily_update(
        self, repository: AnalyticsRepository
    ) -> None:
        """Test that upsert updates existing records."""
        stats1 = PlatformDailyStats(
            repo_id="test_repo",
            stat_date=date(2026, 3, 29),
            platform_id="wechat",
            publish_count=5,
            read_count=10000,
            like_count=500,
            comment_count=100,
            favorite_count=200,
            share_count=50,
            follow_count=30,
            fans_delta=150,
            revenue_amount=100.0,
        )

        repository.upsert_platform_daily(stats1)

        # Update with different values
        stats2 = PlatformDailyStats(
            repo_id="test_repo",
            stat_date=date(2026, 3, 29),
            platform_id="wechat",
            publish_count=7,
            read_count=15000,
            like_count=700,
            comment_count=150,
            favorite_count=250,
            share_count=70,
            follow_count=40,
            fans_delta=200,
            revenue_amount=150.0,
        )

        repository.upsert_platform_daily(stats2)

        # Verify update
        retrieved = repository.get_platform_daily(
            "test_repo", date(2026, 3, 29), "wechat"
        )

        assert retrieved is not None
        assert retrieved.read_count == 15000
        assert retrieved.publish_count == 7

    def test_get_platform_daily_range(
        self, repository: AnalyticsRepository
    ) -> None:
        """Test getting platform daily statistics for a date range."""
        # Insert multiple days
        for day in range(28, 31):
            stats = PlatformDailyStats(
                repo_id="test_repo",
                stat_date=date(2026, 3, day),
                platform_id="wechat",
                publish_count=5,
                read_count=10000 * (day - 27),
                like_count=500,
                comment_count=100,
                favorite_count=200,
                share_count=50,
                follow_count=30,
                fans_delta=150,
                revenue_amount=100.0,
            )
            repository.upsert_platform_daily(stats)

        # Query range
        results = repository.get_platform_daily_range(
            "test_repo", date(2026, 3, 28), date(2026, 3, 30)
        )

        assert len(results) == 3
        assert results[0].stat_date == date(2026, 3, 28)
        assert results[1].stat_date == date(2026, 3, 29)
        assert results[2].stat_date == date(2026, 3, 30)

    def test_get_platform_daily_not_found(
        self, repository: AnalyticsRepository
    ) -> None:
        """Test getting non-existent platform daily stats."""
        result = repository.get_platform_daily(
            "test_repo", date(2026, 3, 29), "nonexistent"
        )

        assert result is None

    def test_get_total_reads_by_platform(
        self, repository: AnalyticsRepository
    ) -> None:
        """Test getting total reads grouped by platform."""
        # Insert data for multiple platforms
        for platform in ["wechat", "zhihu"]:
            stats = PlatformDailyStats(
                repo_id="test_repo",
                stat_date=date(2026, 3, 29),
                platform_id=platform,
                publish_count=5,
                read_count=10000 if platform == "wechat" else 8000,
                like_count=500,
                comment_count=100,
                favorite_count=200,
                share_count=50,
                follow_count=30,
                fans_delta=150,
                revenue_amount=100.0,
            )
            repository.upsert_platform_daily(stats)

        totals = repository.get_total_reads_by_platform(
            "test_repo", date(2026, 3, 28), date(2026, 3, 30)
        )

        assert totals["wechat"] == 10000
        assert totals["zhihu"] == 8000
