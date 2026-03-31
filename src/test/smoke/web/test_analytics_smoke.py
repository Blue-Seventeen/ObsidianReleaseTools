"""Smoke tests for analytics API endpoints.

These tests verify the basic functionality of analytics routes
with real data aggregation and repository context.
"""

import pytest
import tempfile
from pathlib import Path

from src.main.analytics import AnalyticsService
from src.main.analytics.models import PlatformDailyStats
from src.main.infra.migration import initialize_runtime_db
from src.main.repo_context.selector import get_selector, RuntimeDBSelector
from src.main.repo_context.context import RepoContext


@pytest.fixture
def temp_vault():
    """Create a temporary vault directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        vault_path = Path(tmpdir) / "test_vault"
        vault_path.mkdir(parents=True, exist_ok=True)
        yield vault_path


@pytest.fixture
def active_repo_context(temp_vault):
    """Set up and tear down active repository context."""
    selector = get_selector()
    context = RepoContext.from_explicit(temp_vault, repo_id="test-repo-analytics")

    # Initialize database schema
    initialize_runtime_db(context.runtime_db_path)

    selector.set_active_context(context)

    yield context

    selector.clear_active_context()


class TestAnalyticsSmoke:
    """Smoke tests for analytics module."""

    def test_service_initialization(self, active_repo_context):
        """Test that AnalyticsService can be initialized with repo context."""
        service = AnalyticsService()  # Should use active context
        assert service._repo_id == active_repo_context.repo_id
        assert service._db_path == active_repo_context.runtime_db_path

    def test_dashboard_data_structure(self, active_repo_context):
        """Test that get_dashboard_data returns valid structure."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"], f"Expected ok result, got error: {result.get('error', {}).get('message', '')}"

        dashboard = result["result"]
        # Dashboard is serialized to dict
        assert isinstance(dashboard, dict)
        assert "page" in dashboard
        assert "meta" in dashboard
        assert "periods" in dashboard
        assert "heatmap" in dashboard
        assert "top_content" in dashboard
        assert "tags" in dashboard

    def test_period_analytics(self, active_repo_context):
        """Test period analytics for all period types."""
        service = AnalyticsService()

        for period in ["day", "week", "month", "year", "all"]:
            result = service.get_period_analytics(period)
            assert result["ok"], f"Failed for period {period}: {result.get('error', {}).get('message', '')}"

            analytics = result["result"]
            # Analytics is serialized to dict
            assert isinstance(analytics, dict)
            assert "period" in analytics
            assert "summary_cards" in analytics
            assert "trend" in analytics

    def test_platform_performance(self, active_repo_context):
        """Test platform performance data."""
        service = AnalyticsService()

        result = service.get_platform_performance("week")
        assert result["ok"]

        performance = result["result"]
        assert isinstance(performance, list)

    def test_top_content(self, active_repo_context):
        """Test top content rankings."""
        service = AnalyticsService()

        for metric in ["read", "like", "share"]:
            result = service.get_top_content(metric)
            assert result["ok"], f"Failed for metric {metric}: {result.get('error', {}).get('message', '')}"

            top_content = result["result"]
            # TopContent is serialized to dict
            assert isinstance(top_content, dict)
            assert "default_metric" in top_content
            assert "items_by_metric" in top_content

    def test_overview_cards(self, active_repo_context):
        """Test overview cards for dashboard."""
        service = AnalyticsService()

        result = service.get_overview_cards()
        assert result["ok"]

        cards = result["result"]
        assert "cards" in cards
        assert "period" in cards
        assert isinstance(cards["cards"], list)

    def test_database_persistence(self, active_repo_context):
        """Test that data persists across service instances."""
        from datetime import date

        # First service instance - record data
        service1 = AnalyticsService()
        stats = PlatformDailyStats(
            repo_id=active_repo_context.repo_id,
            stat_date=date.today(),
            platform_id="test_platform",
            publish_count=5,
            read_count=1000,
            like_count=50,
        )
        record_result = service1.record_platform_stats(stats)
        assert record_result["ok"]

        # Second service instance - retrieve data
        service2 = AnalyticsService()
        result = service2.get_period_analytics("day")
        assert result["ok"]


class TestAnalyticsAccessors:
    """Smoke tests for analytics repository context accessor."""

    def test_analytics_accessor_context(self, active_repo_context):
        """Test that analytics_accessor returns correct context."""
        from src.main.repo_context.accessor import analytics_accessor

        db_path = analytics_accessor.get_runtime_db_path()
        assert db_path == active_repo_context.runtime_db_path

        repo_info = analytics_accessor.get_repository_info()
        assert repo_info["repo_id"] == active_repo_context.repo_id
        assert repo_info["repo_root"] == active_repo_context.repo_root


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
