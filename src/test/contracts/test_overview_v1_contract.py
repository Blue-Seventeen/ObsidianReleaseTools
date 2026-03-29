"""
Overview Page V1 Contract Tests

Frozen at P4-L3 for overview page contract validation.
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
from src.main.web.routes.console import _build_overview_contract_data


class TestOverviewV1Contract:
    """Contract tests for overview page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/mock/overview/page-data"

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "overview.snapshot.json"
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
            context = RepoContext.from_explicit(vault_path, repo_id="test-overview-contract")

            # Initialize database schema
            initialize_runtime_db(context.runtime_db_path)

            selector.set_active_context(context)

            yield context

            selector.clear_active_context()

    def test_overview_response_structure(self, active_context):
        """Test that overview data returns valid V1 structure."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"], f"Service error: {result.get('error', {}).get('message', '')}"

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)

        self._assert_page_valid(contract_data.get("page"))
        self._assert_metrics_valid(contract_data.get("metrics"))
        self._assert_platform_section_valid(contract_data.get("platformSection"))
        self._assert_activity_section_valid(contract_data.get("activitySection"))
        self._assert_meta_valid(contract_data.get("meta"))

    def test_page_metadata(self, active_context):
        """Test page metadata fields."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)
        page = contract_data.get("page")

        assert page is not None
        assert "title" in page
        assert "description" in page
        assert "systemStatus" in page

        # Validate system status
        system_status = page["systemStatus"]
        assert "label" in system_status
        assert "tone" in system_status
        assert "version" in system_status

    def test_metrics_structure(self, active_context):
        """Test metrics array structure."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)
        metrics = contract_data.get("metrics")

        assert isinstance(metrics, list)

        for metric in metrics:
            assert "id" in metric
            assert "label" in metric
            assert "value" in metric
            assert "trend" in metric

            # Validate trend structure
            trend = metric["trend"]
            assert "type" in trend
            assert "label" in trend

            # Optional fields
            if "suffix" in metric:
                assert isinstance(metric["suffix"], str)
            if "tag" in metric:
                assert isinstance(metric["tag"], str)
            if "icon" in metric:
                assert isinstance(metric["icon"], str)
            if "accent" in metric:
                assert isinstance(metric["accent"], str)

    def test_platform_section(self, active_context):
        """Test platform section structure."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)
        platform_section = contract_data.get("platformSection")

        assert platform_section is not None
        assert "title" in platform_section
        assert "actionText" in platform_section
        assert "items" in platform_section

        # Validate platform items
        for item in platform_section["items"]:
            assert "id" in item
            assert "name" in item
            assert "icon" in item
            assert "accountSummary" in item
            assert "statusLabel" in item
            assert "statusTone" in item
            assert "accent" in item
            assert "onlineAccounts" in item
            assert "totalAccounts" in item
            assert "progress" in item

            # Optional hoverText
            if "hoverText" in item:
                assert item["hoverText"] is None or isinstance(item["hoverText"], str)

    def test_activity_section(self, active_context):
        """Test activity section structure."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)
        activity_section = contract_data.get("activitySection")

        assert activity_section is not None
        assert "title" in activity_section
        assert "actionText" in activity_section
        assert "items" in activity_section
        assert "systemUptime" in activity_section

        # Validate activity items
        for item in activity_section["items"]:
            assert "type" in item
            assert "message" in item
            assert "timeAgo" in item

            # Optional messageId
            if "messageId" in item:
                assert item["messageId"] is None or isinstance(item["messageId"], str)

        # Validate system uptime
        uptime = activity_section["systemUptime"]
        assert "label" in uptime
        assert "value" in uptime

    def test_sidebar_data(self, active_context):
        """Test sidebar data structure."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)
        sidebar = contract_data.get("sidebar")

        assert sidebar is not None
        if "unreadMessageCount" in sidebar:
            assert isinstance(sidebar["unreadMessageCount"], int)

    def test_meta_frozen_at(self, active_context):
        """Test that meta contains frozenAt field."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)
        meta = contract_data.get("meta")

        assert meta is not None
        assert "frozenAt" in meta
        assert "schemaVersion" in meta
        assert meta["frozenAt"] == "P4-L3"

    def test_metrics_card_mapping(self, active_context):
        """Test that analytics cards are correctly mapped to overview metrics."""
        service = AnalyticsService()
        result = service.get_overview_cards()

        assert result["ok"]

        overview_data = result["result"]
        contract_data = _build_overview_contract_data(overview_data)
        metrics = contract_data.get("metrics")

        # Should have exactly 4 metrics
        assert len(metrics) <= 4

        # Verify each metric has required fields
        expected_ids = ["published", "platforms", "tasks", "successRate"]
        actual_ids = [m["id"] for m in metrics]

        for expected_id in expected_ids:
            assert expected_id in actual_ids, f"Missing metric ID: {expected_id}"

    # Assertion helpers

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "description" in page
        assert "systemStatus" in page

    def _assert_metrics_valid(self, metrics: list) -> None:
        """Assert metrics array is valid."""
        assert isinstance(metrics, list)
        for metric in metrics:
            assert "id" in metric
            assert "label" in metric
            assert "value" in metric
            assert "trend" in metric

    def _assert_platform_section_valid(self, section: Dict[str, Any]) -> None:
        """Assert platform section is valid."""
        assert section is not None
        assert "title" in section
        assert "items" in section
        assert isinstance(section["items"], list)

    def _assert_activity_section_valid(self, section: Dict[str, Any]) -> None:
        """Assert activity section is valid."""
        assert section is not None
        assert "title" in section
        assert "items" in section
        assert "systemUptime" in section

    def _assert_meta_valid(self, meta: Dict[str, Any]) -> None:
        """Assert meta metadata is valid."""
        assert meta is not None
        assert "frozenAt" in meta
        assert "schemaVersion" in meta
