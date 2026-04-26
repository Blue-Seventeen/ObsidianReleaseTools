"""Smoke tests for analytics module integration."""

from __future__ import annotations

import pytest
from datetime import date
from pathlib import Path

from src.main.analytics.models import PlatformDailyStats
from src.main.analytics.repository import AnalyticsRepository
from src.main.analytics.service import AnalyticsService
from src.main.infra.db import SQLiteDatabase


@pytest.fixture
def analytics_db(tmp_path: Path) -> SQLiteDatabase:
    """Create a test repository runtime database with full analytics schema.

    Args:
        tmp_path: Temporary path fixture

    Returns:
        Runtime database instance with analytics schema
    """
    db_path = tmp_path / "test_runtime.db"

    # Use the actual schema file
    schema_path = (
        Path(__file__).parent.parent.parent.parent.parent
        / "res"
        / "schema"
        / "runtime_db_schema.sql"
    )

    if not schema_path.exists():
        # Fallback to minimal schema for testing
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
            repo_fingerprint TEXT NOT NULL UNIQUE,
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

        INSERT INTO repository_profile (repo_id, repo_name, repo_root, repo_fingerprint, created_at, updated_at)
        VALUES ('test_repo', 'Test', '/test', 'fp123', datetime('now'), datetime('now'));

        INSERT OR IGNORE INTO schema_meta (schema_name, schema_version, app_version, applied_at, notes)
        VALUES ('runtime', 1, '0.1.0', datetime('now'), 'Test');
        """
        db = SQLiteDatabase(db_path)
        db.initialize(schema_sql)
    else:
        db = SQLiteDatabase(db_path)
        db.execute_script_file(schema_path)

        # Ensure test repository exists
        try:
            db.execute(
                """
                INSERT INTO repository_profile (repo_id, repo_name, repo_root, repo_fingerprint, created_at, updated_at)
                VALUES ('test_repo', 'Test', '/test', 'fp123', datetime('now'), datetime('now'))
                """
            )
        except Exception:
            pass  # May already exist

    return db


@pytest.fixture
def sample_analytics_data(analytics_db: SQLiteDatabase) -> None:
    """Insert sample analytics data for testing.

    Args:
        analytics_db: Database fixture
    """
    repo = AnalyticsRepository(analytics_db)

    # Insert platform daily stats for the past week
    today = date.today()
    for days_ago in range(7, 0, -1):
        stat_date = today - __import__("datetime").timedelta(days=days_ago)

        for platform in ["wechat", "zhihu", "csdn"]:
            stats = PlatformDailyStats(
                repo_id="test_repo",
                stat_date=stat_date,
                platform_id=platform,
                publish_count=3 + (3 if platform == "wechat" else 0),
                read_count=10000 * (8 - days_ago) + (2000 if platform == "wechat" else 0),
                like_count=500,
                comment_count=100,
                favorite_count=200,
                share_count=50,
                follow_count=30,
                fans_delta=150 - days_ago * 10,
                revenue_amount=100.0,
            )
            repo.upsert_platform_daily(stats)


class TestAnalyticsSmoke:
    """Smoke tests for analytics module."""

    def test_repository_upsert_and_retrieve(
        self, analytics_db: SQLiteDatabase
    ) -> None:
        """Test repository can upsert and retrieve platform stats."""
        repo = AnalyticsRepository(analytics_db)

        stats = PlatformDailyStats(
            repo_id="test_repo",
            stat_date=date.today(),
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

        repo.upsert_platform_daily(stats)

        retrieved = repo.get_platform_daily(
            "test_repo", date.today(), "wechat"
        )

        assert retrieved is not None
        assert retrieved.read_count == 10000
        assert retrieved.platform_id == "wechat"

    def test_service_get_overview_cards(
        self, analytics_db: SQLiteDatabase, sample_analytics_data: None
    ) -> None:
        """Test service can get overview cards."""
        # Mock the repo context to use our test database
        from src.main import repo_context

        try:
            # Set up a test context
            context = repo_context.RepoContext.from_explicit(
                "/test", repo_id="test_repo"
            )
            selector = repo_context.get_selector()
            selector.set_active_context(context)

            service = AnalyticsService(str(analytics_db.path))
            result = service.get_overview_cards()

            # Service now returns dict, not Result
            assert result["ok"] is True
            data = result["result"]
            assert "cards" in data
            assert len(data["cards"]) == 4  # read, engagement, fans, revenue

        finally:
            # Clean up context
            selector = repo_context.get_selector()
            selector.clear_active_context()

    def test_aggregator_build_period_analytics(
        self, analytics_db: SQLiteDatabase, sample_analytics_data: None
    ) -> None:
        """Test aggregator can build period analytics."""
        from src.main.analytics.aggregator import AnalyticsAggregator
        from src.main.analytics.models import PeriodType

        repo = AnalyticsRepository(analytics_db)
        aggregator = AnalyticsAggregator("test_repo", repo)

        analytics = aggregator.build_period_analytics(PeriodType.WEEK)

        assert analytics.period == PeriodType.WEEK
        assert len(analytics.summary_cards) == 4
        assert analytics.trend is not None
        assert len(analytics.trend.labels) > 0

    def test_full_dashboard_flow(
        self, analytics_db: SQLiteDatabase, sample_analytics_data: None
    ) -> None:
        """Test end-to-end dashboard data building."""
        from src.main import repo_context

        try:
            # Set up test context
            context = repo_context.RepoContext.from_explicit(
                "/test", repo_id="test_repo"
            )
            selector = repo_context.get_selector()
            selector.set_active_context(context)

            service = AnalyticsService(str(analytics_db.path))
            result = service.get_dashboard_data()

            # Service returns dict in ok_result format
            # ok_result serializes dataclasses to dicts
            assert result["ok"] is True
            dashboard = result["result"]

            # After serialization, dashboard is a dict
            assert isinstance(dashboard, dict)
            assert dashboard["page"]["title"] == "数据分析"
            assert dashboard["meta"] is not None
            assert len(dashboard["periods"]) > 0
            assert dashboard["heatmap"] is not None
            assert dashboard["top_content"] is not None
            assert dashboard["tags"] is not None

        finally:
            selector = repo_context.get_selector()
            selector.clear_active_context()

    def test_record_platform_stats_flow(
        self, analytics_db: SQLiteDatabase
    ) -> None:
        """Test recording platform stats through service."""
        from src.main import repo_context

        try:
            context = repo_context.RepoContext.from_explicit(
                "/test", repo_id="test_repo"
            )
            selector = repo_context.get_selector()
            selector.set_active_context(context)

            service = AnalyticsService(str(analytics_db.path))

            stats = PlatformDailyStats(
                repo_id="test_repo",
                stat_date=date.today(),
                platform_id="juejin",
                publish_count=2,
                read_count=5000,
                like_count=300,
                comment_count=50,
                favorite_count=100,
                share_count=25,
                follow_count=15,
                fans_delta=80,
                revenue_amount=50.0,
            )

            result = service.record_platform_stats(stats)
            assert result["ok"] is True

            # Verify it was recorded
            repo = AnalyticsRepository(analytics_db)
            retrieved = repo.get_platform_daily(
                "test_repo", date.today(), "juejin"
            )
            assert retrieved is not None
            assert retrieved.read_count == 5000

        finally:
            selector = repo_context.get_selector()
            selector.clear_active_context()
