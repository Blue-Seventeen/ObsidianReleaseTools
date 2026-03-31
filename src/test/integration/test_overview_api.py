"""API endpoint tests for overview page.

Tests the actual Flask API endpoint responses against the V1 contract.
"""

import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from src.main.infra.migration import initialize_runtime_db
from src.main.repo_context.selector import get_selector
from src.main.repo_context.context import RepoContext
from src.main.web.app import create_app


@pytest.fixture
def app_with_context():
    """Create a test app with active repository context."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        vault_path = tmp_path / "test_vault"
        vault_path.mkdir(parents=True, exist_ok=True)

        # Create runtime db path
        runtime_db_path = tmp_path / "runtime" / "runtime.db"
        runtime_db_path.parent.mkdir(parents=True, exist_ok=True)

        # Create repo context
        selector = get_selector()
        context = RepoContext.from_explicit(vault_path, repo_id="test-api-overview")
        initialize_runtime_db(context.runtime_db_path)

        # Patch the repo context accessor
        def mock_get_runtime_db_path():
            return str(context.runtime_db_path)

        def mock_get_repository_info():
            return {
                "repo_id": context.repo_id,
                "repo_root": str(context.repo_root),
                "repo_fingerprint": context.repo_fingerprint,
                "source": "explicit"
            }

        with patch("src.main.repo_context.accessor.analytics_accessor.get_runtime_db_path", side_effect=mock_get_runtime_db_path), \
             patch("src.main.repo_context.accessor.analytics_accessor.get_repository_info", side_effect=mock_get_repository_info):

            # Create app
            app = create_app(
                root_path=tmp_path,
                service_config_overrides={"plugin_scan_path": str(Path.cwd() / "plugins")},
                testing=True,
            )
            yield app


class TestOverviewAPIEndpoint:
    """Tests for /api/mock/overview/page-data endpoint."""

    def test_api_response_format(self, app_with_context):
        """Test that API returns correct response format with ok=true."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        assert response.status_code == 200
        data = response.get_json()
        assert data["ok"] is True
        assert "data" in data
        assert "error" not in data or data.get("error") is None

    def test_api_data_structure(self, app_with_context):
        """Test that API data contains all required sections."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        data = response.get_json()["data"]

        # Required top-level sections
        assert "page" in data
        assert "metrics" in data
        assert "platformSection" in data
        assert "activitySection" in data
        assert "sidebar" in data
        assert "meta" in data

    def test_api_page_metadata(self, app_with_context):
        """Test page metadata fields."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        page = response.get_json()["data"]["page"]

        assert page["title"] == "全局概览"
        assert page["description"] == "系统运行状态与核心指标一览"
        assert "systemStatus" in page

        system_status = page["systemStatus"]
        assert system_status["label"] == "系统正常运行"
        assert system_status["tone"] == "success"
        assert system_status["version"] == "v1.0.0"

    def test_api_metrics_structure(self, app_with_context):
        """Test metrics array structure and content."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        metrics = response.get_json()["data"]["metrics"]

        assert isinstance(metrics, list)
        assert len(metrics) == 4

        # Check each metric has required fields
        for metric in metrics:
            assert "id" in metric
            assert "label" in metric
            assert "value" in metric
            assert "suffix" in metric
            assert "tag" in metric
            assert "icon" in metric
            assert "accent" in metric
            assert "trend" in metric

            # Check trend structure
            trend = metric["trend"]
            assert "type" in trend
            assert "label" in trend

        # Check expected metric IDs
        metric_ids = [m["id"] for m in metrics]
        expected_ids = ["published", "platforms", "tasks", "successRate"]
        for expected_id in expected_ids:
            assert expected_id in metric_ids

    def test_api_platform_section(self, app_with_context):
        """Test platform section structure."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        platform_section = response.get_json()["data"]["platformSection"]

        assert platform_section["title"] == "平台状态"
        assert platform_section["actionText"] == "查看全部"
        assert "items" in platform_section

        items = platform_section["items"]
        assert len(items) == 5

        # Check platform item structure
        for item in items:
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

    def test_api_activity_section(self, app_with_context):
        """Test activity section structure."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        activity_section = response.get_json()["data"]["activitySection"]

        assert activity_section["title"] == "最近动态"
        assert activity_section["actionText"] == "查看消息"
        assert "items" in activity_section
        assert "systemUptime" in activity_section

        # Check activity items
        items = activity_section["items"]
        assert isinstance(items, list)

        for item in items:
            assert "type" in item
            assert "message" in item
            assert "timeAgo" in item
            # messageId is optional

        # Check system uptime
        uptime = activity_section["systemUptime"]
        assert "label" in uptime
        assert "value" in uptime
        # Verify uptime format: "X天 Y小时 Z分钟"
        assert "天" in uptime["value"]
        assert "小时" in uptime["value"]
        assert "分钟" in uptime["value"]

    def test_api_sidebar_data(self, app_with_context):
        """Test sidebar data structure."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        sidebar = response.get_json()["data"]["sidebar"]

        assert "unreadMessageCount" in sidebar
        assert isinstance(sidebar["unreadMessageCount"], int)

    def test_api_meta_fields(self, app_with_context):
        """Test meta configuration fields."""
        client = app_with_context.test_client()
        response = client.get("/api/mock/overview/page-data")

        meta = response.get_json()["data"]["meta"]

        assert "refreshIntervalMs" in meta
        assert "frozenAt" in meta
        assert "schemaVersion" in meta

        assert meta["refreshIntervalMs"] == 30000
        assert meta["frozenAt"] == "P4-L3"
        assert meta["schemaVersion"] == "1.0.0"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
