"""Smoke tests for overview page API endpoints.

These tests verify the basic functionality of the overview/summary
endpoints that provide global dashboard data.
"""

import pytest
import tempfile
from pathlib import Path

from src.main.analytics import AnalyticsService
from src.main.infra.migration import initialize_runtime_db
from src.main.repo_context.selector import get_selector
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
    context = RepoContext.from_explicit(temp_vault, repo_id="test-repo-overview")

    # Initialize database schema
    initialize_runtime_db(context.runtime_db_path)

    selector.set_active_context(context)

    yield context

    selector.clear_active_context()


class TestOverviewSmoke:
    """Smoke tests for overview page functionality."""

    def test_overview_cards_structure(self, active_repo_context):
        """Test that overview cards have correct structure."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"], f"Expected ok result, got error: {result.get('error', {}).get('message', '')}"

        data = result["result"]
        assert "cards" in data
        assert "period" in data

        cards = data["cards"]
        assert isinstance(cards, list)

        # Verify card structure
        for card in cards:
            assert "key" in card
            assert "label" in card
            assert "value" in card
            assert "detail" in card
            assert "trend_direction" in card
            assert "trend_value" in card

    def test_overview_cards_content(self, active_repo_context):
        """Test that overview cards contain expected metrics."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        cards = result["result"]["cards"]
        card_keys = [card["key"] for card in cards]

        # Should have at least some expected metric keys
        expected_keys = ["read", "engagement", "fans", "revenue"]
        for key in expected_keys:
            # At least one of these should be present
            assert any(k in key or key in k for k in card_keys), f"Expected metric {key} not found"

    def test_overview_period(self, active_repo_context):
        """Test that overview has correct period designation."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        period = result["result"]["period"]
        assert period in ["day", "today", "week", "month"]

    def test_overview_value_formatting(self, active_repo_context):
        """Test that overview card values are properly formatted."""
        from datetime import date
        from src.main.analytics.models import PlatformDailyStats

        service = AnalyticsService()

        # Add some test data
        stats = PlatformDailyStats(
            repo_id=active_repo_context.repo_id,
            stat_date=date.today(),
            platform_id="test",
            publish_count=10,
            read_count=5000,
            like_count=250,
            comment_count=50,
            share_count=25,
            follow_count=10,
            fans_delta=100,
            revenue_amount=50.0,
        )
        record_result = service.record_platform_stats(stats)
        assert record_result["ok"]

        # Get overview cards
        result = service.get_overview_cards()
        assert result["ok"]

        cards = result["result"]["cards"]

        # Check that values are strings
        for card in cards:
            assert isinstance(card["value"], str)

    def test_overview_with_no_data(self, active_repo_context):
        """Test overview behavior when no analytics data exists."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        # Should still return ok result even with no data
        assert result["ok"]

        # Cards should be present (even if empty/zero values)
        assert "cards" in result["result"]


class TestOverviewAccessors:
    """Smoke tests for overview using repository context accessors."""

    def test_overview_with_accessor(self, active_repo_context):
        """Test that overview works through accessor pattern."""
        from src.main.repo_context.accessor import analytics_accessor

        # Get database path through accessor
        db_path = analytics_accessor.get_runtime_db_path()

        # Create service with explicit path
        service = AnalyticsService(db_path=db_path)
        result = service.get_overview_cards()

        assert result["ok"]

    def test_overview_repo_info(self, active_repo_context):
        """Test that repository info is accessible for overview."""
        from src.main.repo_context.accessor import analytics_accessor

        repo_info = analytics_accessor.get_repository_info()

        assert "repo_id" in repo_info
        assert "repo_root" in repo_info
        assert "repo_fingerprint" in repo_info
        assert "source" in repo_info

        assert repo_info["repo_id"] == active_repo_context.repo_id


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
