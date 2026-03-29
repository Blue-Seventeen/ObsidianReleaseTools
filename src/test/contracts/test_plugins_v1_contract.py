"""
Plugins Page V1 Contract Tests

Frozen at P4-L3 for plugins page contract validation.
"""

import pytest
import json
from pathlib import Path
from typing import Any, Dict


class TestPluginsV1Contract:
    """Contract tests for plugins page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/mock/plugins/page-data"
    ACTION_ENDPOINT = "/api/mock/plugins"

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "plugins.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def test_page_data_response_structure(self, client):
        """Test GET /api/mock/plugins/page-data returns valid V1 structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200
        assert response.content_type == "application/json"

        response_data = response.json
        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        self._assert_page_valid(data.get("page"))
        self._assert_summary_valid(data.get("summary"))
        self._assert_installed_section_valid(data.get("installedSection"))
        self._assert_marketplace_section_valid(data.get("marketplaceSection"))
        self._assert_plugin_configs_valid(data.get("pluginConfigs"))
        self._assert_messages_valid(data.get("messages"))
        self._assert_meta_valid(data.get("meta"))

    def test_plugin_action_returns_message_wrapper(self, client):
        """Test plugin actions return message wrapper."""
        response = client.post(f"{self.ACTION_ENDPOINT}/install", json={"pluginId": "test-plugin"})
        assert response.status_code == 200

        response_data = response.json
        # Handle api_success wrapper: {"ok": true, "data": {...}}
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        assert "message" in data
        assert isinstance(data["message"], str)

    def test_plugin_config_structure(self, client):
        """Test plugin configuration data structure."""
        data = self.load_snapshot()
        for plugin_id, config in data.get("pluginConfigs", {}).items():
            self._assert_plugin_config_valid(config)

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "subtitle" in page

    def _assert_summary_valid(self, summary: Dict[str, Any]) -> None:
        """Assert summary section is valid."""
        assert summary is not None
        assert "runningCount" in summary
        assert isinstance(summary["runningCount"], int)
        assert summary["runningCount"] >= 0

    def _assert_installed_section_valid(self, section: Dict[str, Any]) -> None:
        """Assert installed section is valid."""
        assert section is not None
        assert "cards" in section
        assert isinstance(section["cards"], list)
        for card in section["cards"]:
            assert "id" in card
            assert "name" in card
            assert "toggleActive" in card

    def _assert_marketplace_section_valid(self, section: Dict[str, Any]) -> None:
        """Assert marketplace section is valid."""
        assert section is not None
        assert "cards" in section
        for card in section["cards"]:
            assert "id" in card
            assert "name" in card
            assert "stats" in card

    def _assert_plugin_configs_valid(self, configs: Dict[str, Any]) -> None:
        """Assert plugin configurations are valid."""
        assert isinstance(configs, dict)
        for plugin_id, config in configs.items():
            assert "title" in config
            assert "saveActionLabel" in config

    def _assert_messages_valid(self, messages: Dict[str, Any]) -> None:
        """Assert message templates are valid."""
        assert messages is not None
        required_keys = ["loadFailed", "toggleOn", "toggleOff", "installDone"]
        for key in required_keys:
            assert key in messages

    def _assert_meta_valid(self, meta: Dict[str, Any]) -> None:
        """Assert metadata is valid."""
        assert meta is not None
        assert meta.get("frozenAt") == "P4-L3"

    def _assert_plugin_config_valid(self, config: Dict[str, Any]) -> None:
        """Assert single plugin config is valid."""
        assert "title" in config
        assert "saveActionLabel" in config
        if "fields" in config:
            for field in config["fields"]:
                assert "label" in field
                assert "type" in field
