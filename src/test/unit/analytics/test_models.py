"""Unit tests for analytics models."""

from __future__ import annotations

import pytest
from datetime import date

from src.main.analytics.models import (
    ArticleSnapshot,
    PeriodType,
    PlatformDailyStats,
    SummaryCard,
    TagDailyStats,
)


class TestSummaryCard:
    """Tests for SummaryCard model."""

    def test_create_summary_card(self) -> None:
        """Test creating a summary card."""
        card = SummaryCard(
            key="read",
            label="总阅读量",
            value="12.8K",
            detail="较昨日 +2,450",
            trend_direction="up",
            trend_value="+23.5%",
        )

        assert card.key == "read"
        assert card.label == "总阅读量"
        assert card.value == "12.8K"
        assert card.trend_direction == "up"


class TestPlatformDailyStats:
    """Tests for PlatformDailyStats model."""

    def test_create_platform_daily_stats(self) -> None:
        """Test creating platform daily statistics."""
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

        assert stats.repo_id == "test_repo"
        assert stats.platform_id == "wechat"
        assert stats.read_count == 10000
        assert stats.fans_delta == 150


class TestArticleSnapshot:
    """Tests for ArticleSnapshot model."""

    def test_create_article_snapshot(self) -> None:
        """Test creating an article snapshot."""
        snapshot = ArticleSnapshot(
            repo_id="test_repo",
            article_id="article_1",
            article_title="Test Article",
            platform_id="zhihu",
            record_id="record_1",
            snapshot_date=date(2026, 3, 29),
            read_count=5000,
            like_count=200,
            comment_count=50,
            share_count=30,
            favorite_count=100,
            revenue_amount=50.0,
        )

        assert snapshot.repo_id == "test_repo"
        assert snapshot.article_id == "article_1"
        assert snapshot.platform_id == "zhihu"
        assert snapshot.read_count == 5000


class TestTagDailyStats:
    """Tests for TagDailyStats model."""

    def test_create_tag_daily_stats(self) -> None:
        """Test creating tag daily statistics."""
        stats = TagDailyStats(
            repo_id="test_repo",
            stat_date=date(2026, 3, 29),
            platform_id="wechat",
            tag_name="Python",
            article_count=10,
            read_count=50000,
            engagement_count=5000,
            revenue_amount=500.0,
        )

        assert stats.repo_id == "test_repo"
        assert stats.tag_name == "Python"
        assert stats.article_count == 10
        assert stats.read_count == 50000


class TestPeriodType:
    """Tests for PeriodType enum."""

    def test_period_type_values(self) -> None:
        """Test period type enum values."""
        assert PeriodType.TODAY.value == "day"
        assert PeriodType.WEEK.value == "week"
        assert PeriodType.MONTH.value == "month"
        assert PeriodType.YEAR.value == "year"
        assert PeriodType.ALL.value == "all"

    def test_period_type_from_string(self) -> None:
        """Test creating period type from string."""
        assert PeriodType("day") == PeriodType.TODAY
        assert PeriodType("week") == PeriodType.WEEK
        assert PeriodType("month") == PeriodType.MONTH
        assert PeriodType("year") == PeriodType.YEAR
        assert PeriodType("all") == PeriodType.ALL
