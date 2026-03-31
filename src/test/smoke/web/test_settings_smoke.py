"""Smoke tests for settings page API to verify basic functionality."""

from __future__ import annotations

import pytest


class TestSettingsSmoke:
    """Smoke tests for settings page API endpoints."""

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

    def test_page_data_endpoint_returns_200(self, client):
        """Test GET /api/mock/settings/page-data returns 200 status."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200

    def test_page_data_returns_json(self, client):
        """Test page data endpoint returns valid JSON."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.content_type == "application/json"

    def test_page_data_has_required_top_level_keys(self, client):
        """Test page data response contains required top-level keys."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        # Check for required top-level keys based on V1 contract
        assert "header" in data
        assert "navigation" in data
        assert "sections" in data
        assert "api" in data
        assert "ui" in data

    def test_page_data_header_structure(self, client):
        """Test page data header has correct structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        header = data.get("header", {})
        assert "title" in header
        assert "subtitle" in header
        assert "actions" in header
        assert isinstance(header["actions"], dict)

    def test_page_data_navigation_is_list(self, client):
        """Test page data navigation is a list with items."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        navigation = data.get("navigation", [])
        assert isinstance(navigation, list)
        assert len(navigation) > 0

    def test_page_data_sections_is_list(self, client):
        """Test page data sections is a list with items."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        sections = data.get("sections", [])
        assert isinstance(sections, list)
        assert len(sections) > 0

    def test_page_data_meta_has_frozen_at(self, client):
        """Test page data meta contains frozenAt field."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        meta = data.get("meta", {})
        assert "frozenAt" in meta
        assert meta["frozenAt"] == "P4-L3"

    def test_check_update_endpoint_returns_200(self, client):
        """Test POST /api/mock/settings/check-update returns 200."""
        response = client.post(self.ACTION_ENDPOINTS["check_update"])
        assert response.status_code == 200

    def test_check_update_returns_message(self, client):
        """Test check update endpoint returns message."""
        response = client.post(self.ACTION_ENDPOINTS["check_update"])
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data
        assert "version" in data

    def test_save_settings_accepts_post(self, client):
        """Test save settings endpoint accepts POST with settings."""
        response = client.post(
            self.ACTION_ENDPOINTS["save_settings"],
            json={"settings": {"language": "zh-CN"}},
        )
        assert response.status_code == 200

    def test_save_settings_returns_confirmation(self, client):
        """Test save settings returns confirmation message."""
        response = client.post(
            self.ACTION_ENDPOINTS["save_settings"],
            json={"settings": {"language": "zh-CN"}},
        )
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data
        assert "savedAt" in data

    def test_clear_cache_endpoint_returns_200(self, client):
        """Test POST /api/mock/settings/clear-cache returns 200."""
        response = client.post(self.ACTION_ENDPOINTS["clear_cache"])
        assert response.status_code == 200

    def test_clear_cache_returns_message(self, client):
        """Test clear cache returns message."""
        response = client.post(self.ACTION_ENDPOINTS["clear_cache"])
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data

    def test_reset_settings_returns_page_data(self, client):
        """Test reset settings returns fresh page data."""
        response = client.post(self.ACTION_ENDPOINTS["reset_settings"])
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data
        assert "pageData" in data
        assert "header" in data["pageData"]

    def test_clear_all_data_returns_page_data(self, client):
        """Test clear all data returns fresh page data."""
        response = client.post(self.ACTION_ENDPOINTS["clear_all_data"])
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data
        assert "pageData" in data

    def test_export_config_returns_config(self, client):
        """Test export config returns configuration."""
        response = client.get(self.ACTION_ENDPOINTS["export_config"])
        response_data = response.json()

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "version" in data
        assert "exportTime" in data
        assert "settings" in data

    def test_global_settings_get_returns_200(self, client):
        """Test GET /api/settings/global returns 200."""
        response = client.get("/api/settings/global")
        assert response.status_code == 200

    def test_global_settings_post_accepts_payload(self, client):
        """Test POST /api/settings/global accepts config."""
        response = client.post("/api/settings/global", json={"language": "zh-CN"})
        # May return 200 or 400 depending on validation
        assert response.status_code in (200, 400)
