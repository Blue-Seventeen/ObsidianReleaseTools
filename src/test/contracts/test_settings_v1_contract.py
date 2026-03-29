"""
Settings Page V1 Contract Tests

Frozen at P4-L3 for settings page contract validation.
Tests verify API response structure matches frozen V1 schema.
"""

import pytest
import json
from pathlib import Path
from typing import Any, Dict


class TestSettingsV1Contract:
    """Contract tests for settings page V1 API."""

    # API endpoint constants
    PAGE_DATA_ENDPOINT = "/api/mock/settings/page-data"
    ACTION_ENDPOINTS = {
        "check_update": "/api/mock/settings/check-update",
        "save_settings": "/api/mock/settings/save",
        "clear_cache": "/api/mock/settings/clear-cache",
        "reset_settings": "/api/mock/settings/reset",
        "clear_all_data": "/api/mock/settings/clear-all",
        "export_config": "/api/mock/settings/export",
    }

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "settings.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def load_schema() -> Dict[str, Any]:
        """Load the V1 schema definition."""
        schema_path = Path(__file__).parent / "web_v1" / "settings.schema.json"
        with open(schema_path, "r", encoding="utf-8") as f:
            return json.load(f)

    # Response Structure Tests

    def test_page_data_response_structure(self, client):
        """Test GET /api/mock/settings/page-data returns valid V1 structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200
        assert response.content_type == "application/json"

        response_data = response.json
        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        self._assert_header_valid(data.get("header"))
        self._assert_navigation_valid(data.get("navigation"))
        self._assert_sections_valid(data.get("sections"))
        self._assert_api_valid(data.get("api"))
        self._assert_ui_valid(data.get("ui"))
        self._assert_meta_valid(data.get("meta"))

    def test_action_response_wrapper_structure(self, client):
        """Test action endpoints return { message, pageData? } wrapper."""
        # Test save settings response structure
        response = client.post(
            self.ACTION_ENDPOINTS["save_settings"],
            json={"settings": {}},
        )
        assert response.status_code == 200

        response_data = response.json
        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data
        assert isinstance(data["message"], str)
        # pageData is optional on action responses
        if "pageData" in data:
            self._assert_page_data_structure(data["pageData"])

    def test_reset_settings_returns_full_page_data(self, client):
        """Test reset settings action returns complete pageData for refresh."""
        response = client.post(self.ACTION_ENDPOINTS["reset_settings"])
        assert response.status_code == 200

        response_data = response.json
        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data
        assert "pageData" in data
        self._assert_page_data_structure(data["pageData"])

    # Snapshot Validation Tests

    def test_page_data_matches_snapshot(self, client):
        """Test page data response matches V1 snapshot structure."""
        snapshot = self.load_snapshot()
        response = client.get(self.PAGE_DATA_ENDPOINT)

        response_data = response.json
        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        # Compare structure with snapshot (values may differ)
        assert set(data.keys()) == set(snapshot.keys())
        assert "header" in data
        assert "navigation" in data
        assert "sections" in data

    def test_page_data_conforms_to_schema(self, client):
        """Test page data conforms to V1 JSON schema."""
        schema = self.load_schema()
        response = client.get(self.PAGE_DATA_ENDPOINT)

        response_data = response.json
        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        # Basic schema validation (in real implementation, use jsonschema library)
        self._validate_against_schema(data, schema)

    # Helper Validation Methods

    def _assert_header_valid(self, header: Dict[str, Any]) -> None:
        """Assert header structure is valid."""
        assert header is not None
        assert "title" in header
        assert "subtitle" in header
        assert "actions" in header
        assert "checkUpdate" in header["actions"]
        assert "saveSettings" in header["actions"]

    def _assert_navigation_valid(self, navigation: list) -> None:
        """Assert navigation structure is valid."""
        assert isinstance(navigation, list)
        assert len(navigation) > 0
        for item in navigation:
            assert "id" in item
            assert "icon" in item
            assert "label" in item

    def _assert_sections_valid(self, sections: list) -> None:
        """Assert sections structure is valid."""
        assert isinstance(sections, list)
        for section in sections:
            assert "id" in section
            assert "icon" in section
            assert "title" in section
            assert "items" in section
            assert isinstance(section["items"], list)

    def _assert_api_valid(self, api: Dict[str, Any]) -> None:
        """Assert API endpoints configuration is valid."""
        assert api is not None
        assert "checkUpdate" in api
        assert "saveSettings" in api
        # Validate URIs
        for endpoint in api.values():
            assert endpoint.startswith("/api/")

    def _assert_ui_valid(self, ui: Dict[str, Any]) -> None:
        """Assert UI configuration is valid."""
        assert ui is not None
        assert "toastDurationMs" in ui
        assert isinstance(ui["toastDurationMs"], int)

    def _assert_meta_valid(self, meta: Dict[str, Any]) -> None:
        """Assert metadata is valid."""
        assert meta is not None
        assert "frozenAt" in meta
        assert meta["frozenAt"] == "P4-L3"
        assert "schemaVersion" in meta

    def _assert_page_data_structure(self, page_data: Dict[str, Any]) -> None:
        """Assert page data structure matches V1 contract."""
        self._assert_header_valid(page_data.get("header"))
        self._assert_navigation_valid(page_data.get("navigation"))
        self._assert_sections_valid(page_data.get("sections"))

    def _validate_against_schema(self, data: Dict[str, Any], schema: Dict[str, Any]) -> None:
        """Validate data against schema (basic implementation)."""
        required = schema.get("required", [])
        for key in required:
            assert key in data, f"Missing required key: {key}"
        # Recursively validate nested objects (simplified)
        if "properties" in schema:
            for key, prop_schema in schema["properties"].items():
                if key in data and prop_schema.get("type") == "object":
                    self._validate_against_schema(data[key], prop_schema)
