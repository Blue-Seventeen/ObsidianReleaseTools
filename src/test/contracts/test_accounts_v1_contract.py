"""
Accounts Page V1 Contract Tests

Frozen at P4-L3 for accounts page contract validation.
"""

import pytest
import json
from pathlib import Path
from typing import Any, Dict


class TestAccountsV1Contract:
    """Contract tests for accounts page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/accounts/page-data"
    ACTION_ENDPOINTS = {
        "create": "/api/accounts",
        "test_connection": "/api/accounts/test-connection",
    }

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "accounts.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def test_page_data_response_structure(self, client):
        """Test GET /api/accounts/page-data returns valid V1 structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200
        assert response.content_type == "application/json"

        data = response.json
        self._assert_page_valid(data.get("page"))
        self._assert_header_summary_valid(data.get("headerSummary"))
        self._assert_platform_catalog_valid(data.get("platformCatalog"))
        self._assert_table_valid(data.get("table"))
        self._assert_add_modal_valid(data.get("addModal"))

    def test_create_account_response_wrapper(self, client):
        """Test POST /api/accounts returns { message, account } wrapper."""
        response = client.post(
            self.ACTION_ENDPOINTS["create"],
            json={
                "platformId": "test-platform",
                "accountName": "Test Account",
                "accountHandle": "@test",
                "enableAfterCreate": True,
            },
        )
        assert response.status_code == 200

        data = response.json
        assert "message" in data
        assert isinstance(data["message"], str)
        assert "account" in data
        self._assert_account_structure(data["account"])

    def test_test_connection_response(self, client):
        """Test test connection endpoint returns message."""
        response = client.post(
            self.ACTION_ENDPOINTS["test_connection"],
            json={"platformId": "test", "accountName": "test"},
        )
        assert response.status_code == 200
        data = response.json
        assert "message" in data

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "subtitle" in page

    def _assert_header_summary_valid(self, summary: Dict[str, Any]) -> None:
        """Assert header summary is valid."""
        assert summary is not None
        assert "items" in summary
        assert len(summary["items"]) > 0

    def _assert_platform_catalog_valid(self, catalog: Dict[str, Any]) -> None:
        """Assert platform catalog is valid."""
        assert catalog is not None
        assert "items" in catalog
        for platform in catalog["items"]:
            assert "id" in platform
            assert "name" in platform

    def _assert_table_valid(self, table: Dict[str, Any]) -> None:
        """Assert accounts table structure is valid."""
        assert table is not None
        assert "columns" in table
        assert "accounts" in table
        for account in table["accounts"]:
            self._assert_account_structure(account)

    def _assert_add_modal_valid(self, modal: Dict[str, Any]) -> None:
        """Assert add account modal structure is valid."""
        assert modal is not None
        assert "title" in modal
        assert "tabs" in modal

    def _assert_account_structure(self, account: Dict[str, Any]) -> None:
        """Assert single account structure is valid."""
        assert account is not None
        assert "id" in account
        assert "name" in account
        assert "platformId" in account
        assert "statusCode" in account
        assert account["statusCode"] in ["online", "offline", "error", "syncing"]
