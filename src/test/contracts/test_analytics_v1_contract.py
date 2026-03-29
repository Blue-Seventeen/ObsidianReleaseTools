"""
Analytics Page V1 Contract Tests

Frozen at P4-L3 for analytics page contract validation.
Tests verify that real assembled interfaces match the contract schema.
"""

import pytest
import json
import tempfile
from pathlib import Path
from typing import Any, Dict

from src.main.repo_context.selector import get_selector
from src.main.repo_context.context import RepoContext
from src.main.analytics import AnalyticsService
from src.main.web.routes.analytics import _transform_dashboard_to_contract


class TestAnalyticsV1Contract:
    """Contract tests for analytics page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/mock/data-analysis"

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "analytics.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    @pytest.fixture
    def active_context(self):
        """Set up active repository context for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir) / "test_vault"
            vault_path.mkdir(parents=True, exist_ok=True)

            from src.main.infra.migration import initialize_runtime_db

            selector = get_selector()
            context = RepoContext.from_explicit(vault_path, repo_id="test-analytics-contract")

            # Initialize database schema
            initialize_runtime_db(context.runtime_db_path)

            selector.set_active_context(context)

            yield context

            selector.clear_active_context()

    def test_dashboard_response_structure(self, active_context):
        """Test that dashboard data returns valid V1 structure."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"], f"Service error: {result.get('error', {}).get('message', '')}"

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)

        self._assert_page_valid(contract_data.get("page"))
        self._assert_config_valid(contract_data.get("config"))
        self._assert_dashboard_valid(contract_data.get("dashboard"))
        self._assert_meta_valid(contract_data.get("meta"))

    def test_page_metadata(self, active_context):
        """Test page metadata fields."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"]

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)
        page = contract_data.get("page")

        assert "title" in page
        assert "subtitle" in page
        assert "updatedAt" in page

    def test_config_metadata(self, active_context):
        """Test config metadata structure."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"]

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)
        config = contract_data.get("config")

        assert "defaultPeriod" in config
        assert "defaultMetric" in config
        assert "periods" in config
        assert "metrics" in config
        assert "platforms" in config

        # Verify periods structure
        for period_key, period_data in config["periods"].items():
            assert "label" in period_data

        # Verify platforms structure
        for platform_key, platform_data in config["platforms"].items():
            assert "name" in platform_data

    def test_dashboard_periods(self, active_context):
        """Test dashboard periods data structure."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"]

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)
        periods = contract_data.get("dashboard", {}).get("periods", {})

        # Should have all period types
        expected_periods = ["day", "week", "month", "year", "all"]
        for period in expected_periods:
            assert period in periods, f"Missing period: {period}"

            period_data = periods[period]
            assert "summaryCards" in period_data
            assert "trend" in period_data

            # Validate summary cards
            for card in period_data["summaryCards"]:
                assert "key" in card
                assert "label" in card
                assert "value" in card
                # trend info is either nested or at top level
                if "trend" in card:
                    assert "direction" in card["trend"]
                    assert "value" in card["trend"]
                else:
                    assert "trend_direction" in card or "trendDirection" in card
                    assert "trend_value" in card or "trendValue" in card

    def test_dashboard_heatmap(self, active_context):
        """Test dashboard heatmap data structure."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"]

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)
        heatmap = contract_data.get("dashboard", {}).get("heatmap")

        assert heatmap is not None
        assert "subtitle" in heatmap
        assert "months" in heatmap
        assert "rows" in heatmap

        # Verify rows structure
        for row in heatmap["rows"]:
            assert "label" in row
            assert "values" in row

    def test_dashboard_top_content(self, active_context):
        """Test dashboard top content data structure."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"]

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)
        top_content = contract_data.get("dashboard", {}).get("topContent")

        assert top_content is not None
        assert "defaultMetric" in top_content
        assert "itemsByMetric" in top_content

        # Verify items by metric
        for metric, items in top_content["itemsByMetric"].items():
            for item in items:
                assert "title" in item
                assert "platform" in item
                assert "primaryStat" in item
                assert "secondaryStat" in item
                assert "progress" in item

    def test_dashboard_tags(self, active_context):
        """Test dashboard tags data structure."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"]

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)
        tags = contract_data.get("dashboard", {}).get("tags")

        assert tags is not None
        assert "cloud" in tags
        assert "performance" in tags

        # Verify cloud items
        for item in tags["cloud"]:
            assert "label" in item

        # Verify performance items
        for item in tags["performance"]:
            assert "label" in item
            assert "valueLabel" in item
            assert "percentage" in item

    def test_meta_frozen_at(self, active_context):
        """Test that meta contains frozenAt field."""
        service = AnalyticsService()
        result = service.get_dashboard_data()

        assert result["ok"]

        dashboard = result["result"]
        contract_data = _transform_dashboard_to_contract(dashboard)
        meta = contract_data.get("meta")

        assert meta is not None
        assert "frozenAt" in meta
        assert "schemaVersion" in meta

    # Assertion helpers

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "subtitle" in page

    def _assert_config_valid(self, config: Dict[str, Any]) -> None:
        """Assert config configuration is valid."""
        assert config is not None
        assert "defaultPeriod" in config
        assert "defaultMetric" in config
        assert "periods" in config
        assert "metrics" in config
        assert "platforms" in config

    def _assert_dashboard_valid(self, dashboard: Dict[str, Any]) -> None:
        """Assert dashboard data is valid."""
        assert dashboard is not None
        assert "periods" in dashboard
        assert "heatmap" in dashboard
        assert "topContent" in dashboard
        assert "tags" in dashboard

    def _assert_meta_valid(self, meta: Dict[str, Any]) -> None:
        """Assert meta metadata is valid."""
        assert meta is not None
        assert "frozenAt" in meta
        assert "schemaVersion" in meta
