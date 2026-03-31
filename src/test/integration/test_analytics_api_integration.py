"""
Integration test for analytics API endpoint.
Verifies the full HTTP response format matches frontend expectations.
"""

import pytest
import tempfile
from pathlib import Path

from src.main.repo_context.selector import get_selector, reset_selector
from src.main.repo_context.context import RepoContext
from src.main.infra.migration import initialize_runtime_db
from src.main.web.app import create_app


class TestAnalyticsAPIIntegration:
    """Integration tests for analytics API endpoint."""

    @pytest.fixture
    def app_with_context(self):
        """Set up Flask app with active repository context."""
        reset_selector()

        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir) / "test_vault"
            vault_path.mkdir(parents=True, exist_ok=True)

            selector = get_selector()
            context = RepoContext.from_explicit(vault_path, repo_id="test-analytics-api")

            # Initialize database schema
            initialize_runtime_db(context.runtime_db_path)

            selector.set_active_context(context)

            # Create Flask app with the context path
            runtime_path = Path(context.runtime_db_path).parent
            app = create_app(
                root_path=vault_path,
                service_config_overrides={"runtime_path": str(runtime_path)}
            )

            yield app

            selector.clear_active_context()
            reset_selector()

    def test_api_response_format(self, app_with_context):
        """Test that API returns direct data format (not wrapped in api_success)."""
        with app_with_context.test_client() as client:
            response = client.get('/api/mock/data-analysis')

            assert response.status_code == 200
            assert response.content_type == 'application/json'

            import json
            data = json.loads(response.data)

            # Frontend expects direct data, not {"ok": true, "data": {...}}
            assert "ok" not in data or "data" not in data, \
                "Response should not be wrapped in api_success format"
            assert "page" in data, "Response should have 'page' field"
            assert "dashboard" in data, "Response should have 'dashboard' field"
            assert "config" in data, "Response should have 'config' field"
            assert "meta" in data, "Response should have 'meta' field"

    def test_api_page_metadata(self, app_with_context):
        """Test page metadata in API response."""
        with app_with_context.test_client() as client:
            response = client.get('/api/mock/data-analysis')

            data = response.json
            page = data.get("page", {})

            assert "title" in page
            assert "subtitle" in page
            assert "updatedAt" in page

    def test_api_dashboard_structure(self, app_with_context):
        """Test dashboard structure in API response."""
        with app_with_context.test_client() as client:
            response = client.get('/api/mock/data-analysis')

            data = response.json
            dashboard = data.get("dashboard", {})

            assert "periods" in dashboard
            assert "heatmap" in dashboard
            assert "topContent" in dashboard
            assert "tags" in dashboard

            # Check periods have expected keys
            periods = dashboard["periods"]
            expected_periods = ["day", "week", "month", "year", "all"]
            for period in expected_periods:
                assert period in periods, f"Missing period: {period}"

    def test_api_meta_frozen_at(self, app_with_context):
        """Test meta contains frozenAt field."""
        with app_with_context.test_client() as client:
            response = client.get('/api/mock/data-analysis')

            data = response.json
            meta = data.get("meta", {})

            assert "frozenAt" in meta
            assert "schemaVersion" in meta
