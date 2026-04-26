"""
Plugins API Integration Tests

These tests use a real Flask test client to verify the API implementation.
"""

import pytest
from pathlib import Path
import sys
from unittest.mock import patch

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.main.web.app import create_app


REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture()
def app(tmp_path: Path):
    """Create a test app with temporary paths."""
    runtime_db_path = tmp_path / "runtime" / "runtime.db"
    runtime_db_path.parent.mkdir(parents=True, exist_ok=True)

    with patch("src.main.publish.db_repository.get_selector") as mock_db_selector, \
         patch("src.main.publish.message_store.get_selector") as mock_msg_selector:

        mock_db_selector.return_value.get_runtime_db_path.return_value = str(runtime_db_path)
        mock_msg_selector.return_value.get_runtime_db_path.return_value = str(runtime_db_path)

        yield create_app(
            root_path=tmp_path,
            service_config_overrides={
                "plugin_scan_path": str(REPO_ROOT / "plugins"),
            },
            testing=True,
        )


@pytest.fixture
def client(app):
    """Create a test client."""
    return app.test_client()


class TestPluginsAPIIntegration:

    # ========================================================================
    # Page Data Endpoint Tests
    # ========================================================================

    def test_page_data_endpoint_returns_200(self, client):
        """Test GET /api/plugins/page-data returns 200 status."""
        response = client.get("/api/plugins/page-data")
        assert response.status_code == 200
        assert response.content_type == "application/json"

    def test_publish_plugins_endpoint_returns_real_publish_plugins(self, client):
        """Publish plugin list should be built from the real plugin registry."""
        response = client.get("/api/publish/plugins")

        assert response.status_code == 200
        data = response.get_json()
        assert data["ok"] is True

        plugins = data["data"]
        plugin_ids = {plugin["id"] for plugin in plugins}
        assert "plugin-mp.weixin.qq.com" in plugin_ids
        assert "plugin-blog.csdn.net" not in plugin_ids
        assert all(isinstance(plugin["id"], str) for plugin in plugins)

    def test_page_data_has_required_structure(self, client):
        """Test page data has required structure."""
        response = client.get("/api/plugins/page-data")
        response_data = response.json

        # Handle api_success wrapper
        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        # Check required keys
        assert "page" in data
        assert "summary" in data
        assert "installedSection" in data
        assert "marketplaceSection" in data
        assert "pluginConfigs" in data
        assert "messages" in data
        assert "meta" in data

    def test_page_data_summary_has_counts(self, client):
        """Test summary has count fields."""
        response = client.get("/api/plugins/page-data")
        response_data = response.json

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

    def test_page_data_installed_section_valid(self, client):
        """Test installed section has valid structure."""
        response = client.get("/api/plugins/page-data")
        response_data = response.json

        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        installed = data.get("installedSection", {})
        assert "cards" in installed
        assert isinstance(installed["cards"], list)

        # Verify card structure if cards exist
        for card in installed["cards"]:
            assert "id" in card
            assert "name" in card
            assert "toggleActive" in card
            assert "statusLabel" in card
            assert "statusTone" in card

    def test_page_data_meta_frozen_at(self, client):
        """Test meta contains frozenAt field."""
        response = client.get("/api/plugins/page-data")
        response_data = response.json

        if "ok" in response_data and "data" in response_data:
            data = response_data["data"]
        else:
            data = response_data

        meta = data.get("meta", {})
        assert "frozenAt" in meta
        assert meta["frozenAt"] == "P4-L3"

    # ========================================================================
    # Plugin Action Endpoints Tests
    # ========================================================================

    def test_plugins_list_returns_200(self, client):
        """Test GET /api/plugins returns 200."""
        response = client.get("/api/plugins")
        assert response.status_code == 200

    def test_plugins_refresh_returns_200(self, client):
        """Test POST /api/plugins/refresh returns 200."""
        response = client.post("/api/plugins/refresh")
        assert response.status_code == 200

    def test_plugin_enable_invalid_returns_400(self, client):
        """Test POST /api/plugins/<invalid>/enable returns 400."""
        response = client.post("/api/plugins/non-existent-plugin/enable")
        assert response.status_code == 400

    def test_plugin_disable_invalid_returns_400(self, client):
        """Test POST /api/plugins/<invalid>/disable returns 400."""
        response = client.post("/api/plugins/non-existent-plugin/disable")
        assert response.status_code == 400

    def test_plugin_get_invalid_returns_404(self, client):
        """Test GET /api/plugins/<invalid> returns 404."""
        response = client.get("/api/plugins/non-existent-plugin")
        assert response.status_code == 404

    def test_plugin_style_templates_invalid_returns_404(self, client):
        """Test GET /api/plugins/<invalid>/style-templates returns 404."""
        response = client.get("/api/plugins/non-existent-plugin/style-templates")
        assert response.status_code == 404

    def test_install_endpoint_requires_uploaded_file(self, client):
        """Test POST /api/plugins/install validates missing upload payload."""
        response = client.post(
            "/api/plugins/install",
            json={"pluginId": "test-plugin"},
        )
        assert response.status_code == 400

    def test_uninstall_endpoint_accepts_post(self, client):
        """Test POST /api/plugins/uninstall accepts request."""
        response = client.post(
            "/api/plugins/uninstall",
            json={"pluginId": "test-plugin"},
        )
        assert response.status_code == 200
