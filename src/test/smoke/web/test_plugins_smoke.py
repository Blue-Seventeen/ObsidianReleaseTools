"""Smoke tests for plugins page API to verify basic functionality."""

from __future__ import annotations

import pytest


class TestPluginsSmoke:
    """Smoke tests for plugins page API endpoints."""

    # API endpoint constants
    PAGE_DATA_ENDPOINT = "/api/mock/plugins/page-data"
    ACTION_ENDPOINTS = {
        "install": "/api/mock/plugins/install",
        "uninstall": "/api/mock/plugins/uninstall",
    }

    def test_page_data_endpoint_returns_200(self, client):
        """Test GET /api/mock/plugins/page-data returns 200 status."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200

    def test_page_data_returns_json(self, client):
        """Test page data endpoint returns valid JSON."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.content_type == "application/json"

    def test_page_data_has_required_top_level_keys(self, client):
        """Test page data response contains required top-level keys."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        # Check for required top-level keys based on V1 contract
        assert "page" in data
        assert "summary" in data
        assert "installedSection" in data
        assert "marketplaceSection" in data
        assert "pluginConfigs" in data
        assert "messages" in data

    def test_page_data_page_structure(self, client):
        """Test page data page section has correct structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        page = data.get("page", {})
        assert "title" in page
        assert "subtitle" in page

    def test_page_data_summary_has_counts(self, client):
        """Test page data summary has count fields."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        summary = data.get("summary", {})
        assert "runningCount" in summary
        assert "pendingUpdateCount" in summary
        assert "issueCount" in summary
        assert isinstance(summary["runningCount"], int)
        assert isinstance(summary["pendingUpdateCount"], int)
        assert isinstance(summary["issueCount"], int)

    def test_page_data_installed_section_has_cards(self, client):
        """Test installed section has cards list."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        installed = data.get("installedSection", {})
        assert "cards" in installed
        assert isinstance(installed["cards"], list)

    def test_page_data_marketplace_section_exists(self, client):
        """Test marketplace section exists."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        marketplace = data.get("marketplaceSection", {})
        assert "cards" in marketplace
        assert isinstance(marketplace["cards"], list)

    def test_page_data_plugin_configs_is_dict(self, client):
        """Test plugin configs is a dictionary."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        plugin_configs = data.get("pluginConfigs", {})
        assert isinstance(plugin_configs, dict)

    def test_page_data_messages_has_required_keys(self, client):
        """Test messages section has required keys."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        messages = data.get("messages", {})
        required_keys = ["loadFailed", "toggleOn", "toggleOff", "installDone"]
        for key in required_keys:
            assert key in messages

    def test_page_data_meta_has_frozen_at(self, client):
        """Test page data meta contains frozenAt field."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        meta = data.get("meta", {})
        assert "frozenAt" in meta
        assert meta["frozenAt"] == "P4-L3"

    def test_install_endpoint_accepts_post(self, client):
        """Test install endpoint accepts POST."""
        response = client.post(
            self.ACTION_ENDPOINTS["install"],
            json={"pluginId": "test-plugin"},
        )
        assert response.status_code == 200

    def test_install_returns_message(self, client):
        """Test install returns message."""
        response = client.post(
            self.ACTION_ENDPOINTS["install"],
            json={"pluginId": "test-plugin"},
        )
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data

    def test_uninstall_endpoint_accepts_post(self, client):
        """Test uninstall endpoint accepts POST."""
        response = client.post(
            self.ACTION_ENDPOINTS["uninstall"],
            json={"pluginId": "test-plugin"},
        )
        assert response.status_code == 200

    def test_uninstall_returns_message(self, client):
        """Test uninstall returns message."""
        response = client.post(
            self.ACTION_ENDPOINTS["uninstall"],
            json={"pluginId": "test-plugin"},
        )
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data

    def test_plugins_list_returns_200(self, client):
        """Test GET /api/plugins returns 200."""
        response = client.get("/api/plugins")
        assert response.status_code == 200

    def test_plugins_list_returns_snapshot(self, client):
        """Test plugins list returns snapshot structure."""
        response = client.get("/api/plugins")
        response_data = response.json

        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        # Check for snapshot structure
        assert "plugins" in data or "data" in data

    def test_plugins_refresh_returns_200(self, client):
        """Test POST /api/plugins/refresh returns 200."""
        response = client.post("/api/plugins/refresh")
        assert response.status_code == 200

    def test_plugin_get_endpoint_returns_404_for_invalid(self, client):
        """Test GET /api/plugins/<id> returns 404 for invalid plugin."""
        response = client.get("/api/plugins/non-existent-plugin")
        assert response.status_code == 404

    def test_plugin_enable_returns_400_for_invalid(self, client):
        """Test POST /api/plugins/<id>/enable returns 400 for invalid plugin."""
        response = client.post("/api/plugins/non-existent-plugin/enable")
        assert response.status_code == 400

    def test_plugin_disable_returns_400_for_invalid(self, client):
        """Test POST /api/plugins/<id>/disable returns 400 for invalid plugin."""
        response = client.post("/api/plugins/non-existent-plugin/disable")
        assert response.status_code == 400
