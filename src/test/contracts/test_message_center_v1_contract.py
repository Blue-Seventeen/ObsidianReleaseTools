"""
Message Center Page V1 Contract Tests

Frozen at P4-L3 for message center page contract validation.
"""

import pytest
import json
from pathlib import Path
from typing import Any, Dict


class TestMessageCenterV1Contract:
    """Contract tests for message center page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/mock/messages/page-data"
    ACTION_ENDPOINT = "/api/mock/messages"

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "message_center.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def test_page_data_response_structure(self, client):
        """Test GET /api/mock/messages/page-data returns valid V1 structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200
        assert response.content_type == "application/json"

        data = response.json  # response.json is a property in Flask test client, not a method
        self._assert_page_valid(data.get("page"))
        self._assert_overview_cards_valid(data.get("overviewCards"))
        self._assert_filters_valid(data.get("filters"))
        self._assert_messages_valid(data.get("messages"))

    def test_message_detail_structure(self, client):
        """Test individual message detail structure."""
        data = self.load_snapshot()
        for message in data.get("messages", []):
            if message.get("detail"):
                self._assert_message_detail_valid(message["detail"])

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "unreadSuffix" in page

    def _assert_overview_cards_valid(self, cards: list) -> None:
        """Assert overview cards are valid."""
        assert isinstance(cards, list)
        for card in cards:
            assert "id" in card
            assert "filterValue" in card

    def _assert_filters_valid(self, filters: Dict[str, Any]) -> None:
        """Assert filters configuration is valid."""
        assert filters is not None
        assert "defaultValue" in filters
        assert "items" in filters

    def _assert_messages_valid(self, messages: list) -> None:
        """Assert messages list is valid."""
        assert isinstance(messages, list)
        for message in messages:
            self._assert_message_structure_valid(message)

    def _assert_message_structure_valid(self, message: Dict[str, Any]) -> None:
        """Assert single message structure is valid."""
        assert message is not None
        assert "id" in message
        assert "title" in message
        assert "unread" in message
        assert isinstance(message.get("filters", []), list)

    def _assert_message_detail_valid(self, detail: Dict[str, Any]) -> None:
        """Assert message detail structure is valid."""
        assert detail is not None
        assert "actions" in detail
        assert "primaryLabel" in detail["actions"]
        if "flowSteps" in detail:
            for step in detail["flowSteps"]:
                assert "state" in step
