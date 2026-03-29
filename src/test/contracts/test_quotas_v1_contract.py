"""
Quotas Page V1 Contract Tests

Frozen at P4-L3 for quotas page contract validation.
"""

import pytest
import json
from pathlib import Path
from typing import Any, Dict


class TestQuotasV1Contract:
    """Contract tests for quotas page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/mock/quotas/page-data"
    ACTION_BASE_ENDPOINT = "/api/mock/quotas"

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "quotas.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def test_page_data_response_structure(self, client):
        """Test GET /api/mock/quotas/page-data returns valid V1 structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200
        assert response.content_type == "application/json"

        data = response.json
        self._assert_page_valid(data.get("page"))
        self._assert_overview_cards_valid(data.get("overviewCards"))
        self._assert_filters_valid(data.get("filters"))
        self._assert_quota_groups_valid(data.get("quotaGroups"))

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "subtitle" in page

    def _assert_overview_cards_valid(self, cards: list) -> None:
        """Assert overview cards array is valid."""
        assert isinstance(cards, list)
        for card in cards:
            assert "id" in card
            assert "label" in card
            assert "value" in card

    def _assert_filters_valid(self, filters: Dict[str, Any]) -> None:
        """Assert filters configuration is valid."""
        assert filters is not None
        assert "typeOptions" in filters
        assert "statusOptions" in filters

    def _assert_quota_groups_valid(self, groups: list) -> None:
        """Assert quota groups array is valid."""
        assert isinstance(groups, list)
        for group in groups:
            assert "id" in group
            assert "name" in group
            assert "quotaType" in group
            assert "status" in group
